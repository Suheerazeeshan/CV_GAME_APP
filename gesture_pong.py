"""
Gesture Ping-Pong — case-study style pipeline (OpenCV + hand tracking + Pygame).

Workflow mapping (research / gesture-gaming case study):
  (1) Environment    — OpenCV, MediaPipe, Pygame, NumPy; Flask+React portal separately.
  (2) Video capture — VideoCapture, mirror, resolution.
  (3) Hand tracking — MediaPipe Hand Landmarker (Tasks API; robust on current Windows wheels).
  (4) Game UI       — Pygame paddles, ball, AI, score.
  (5) Paddle map    — Hand horizontal position → bottom paddle (+ smoothing).
  (6) Ball physics  — Collisions, spin on paddle hit, scoring.
  (8) Preprocess    — Denoise, LAB+CLAHE, HSV skin segmentation + morphology (mask preview).

Run: python gesture_pong.py
Keys: ESC quit | SPACE pause | R restart | V mask preview | [ / ] slower/faster ball (+ AI)
      Edit BALL_SPEED, AI_SPEED, PADDLE_SMOOTH, FPS at top of this file.
"""
from __future__ import annotations

import math
import random
import sys
import urllib.request
from pathlib import Path

import cv2
import mediapipe as mp
import numpy as np
import pygame
from mediapipe.tasks import python
from mediapipe.tasks.python import vision

SCREEN_W, SCREEN_H = 800, 600
PADDLE_W, PADDLE_H = 110, 14
BALL_RADIUS = 10
# Base speeds (also adjustable in-game with [ and ])
BALL_SPEED = 8.0
AI_SPEED = 10.0
PADDLE_MARGIN_BOTTOM = 36
PADDLE_MARGIN_TOP = 28
WIN_SCORE = 5
PROC_W, PROC_H = 640, 480
FPS = 60
# Paddle follow: lower = snappier hand response (0–1). Try 0.18 for “faster” feel.
PADDLE_SMOOTH = 0.25

MODEL_URL = (
    "https://storage.googleapis.com/mediapipe-models/"
    "hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task"
)


def ensure_hand_model() -> Path:
    root = Path(__file__).resolve().parent
    path = root / "hand_landmarker.task"
    if path.exists() and path.stat().st_size > 1000:
        return path
    print("Downloading hand_landmarker.task (one-time, ~10 MB)...")
    urllib.request.urlretrieve(MODEL_URL, path)
    return path


def skin_mask_hsv(bgr: np.ndarray) -> np.ndarray:
    """HSV colour segmentation to isolate likely skin regions (case-study segmentation step)."""
    hsv = cv2.cvtColor(bgr, cv2.COLOR_BGR2HSV)
    # Two ranges cover more skin tones under varying hue wrap.
    m1 = cv2.inRange(hsv, np.array([0, 40, 50], np.uint8), np.array([25, 255, 255], np.uint8))
    m2 = cv2.inRange(hsv, np.array([160, 40, 50], np.uint8), np.array([180, 255, 255], np.uint8))
    mask = cv2.bitwise_or(m1, m2)
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7))
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, k, iterations=1)
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, k, iterations=2)
    return mask


def preprocess_frame(bgr: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """
    Full preprocessing chain for the live frame.
    Returns:
      enhanced_bgr — fed to MediaPipe (colour preserved after contrast norm).
      skin_mask    — uint8 0/255 for UI preview (segmentation visualization).
    """
    resized = cv2.resize(bgr, (PROC_W, PROC_H))
    # Noise reduction (edge-preserving)
    den = cv2.bilateralFilter(resized, d=7, sigmaColor=75, sigmaSpace=75)
    # Contrast normalization on luminance (LAB + CLAHE)
    lab = cv2.cvtColor(den, cv2.COLOR_BGR2LAB)
    l_ch, a_ch, b_ch = cv2.split(lab)
    clahe = cv2.createCLAHE(clipLimit=2.5, tileGridSize=(8, 8))
    l2 = clahe.apply(l_ch)
    enhanced = cv2.cvtColor(cv2.merge((l2, a_ch, b_ch)), cv2.COLOR_LAB2BGR)
    mask = skin_mask_hsv(enhanced)
    return enhanced, mask


def hand_center_x_from_mask(mask: np.ndarray, cx_landmark: int | None) -> int | None:
    """Optional refinement: bias toward mask centroid if landmark missing (stability)."""
    if cx_landmark is not None:
        return cx_landmark
    m = cv2.moments(mask)
    if m["m00"] < 1e-6:
        return None
    return int(m["m10"] / m["m00"])


class HandTracker:
    def __init__(self, model_path: Path) -> None:
        opts = vision.HandLandmarkerOptions(
            base_options=python.BaseOptions(model_asset_path=str(model_path)),
            num_hands=1,
            min_hand_detection_confidence=0.65,
            min_hand_presence_confidence=0.5,
            min_tracking_confidence=0.5,
            running_mode=vision.RunningMode.VIDEO,
        )
        self._landmarker = vision.HandLandmarker.create_from_options(opts)

    def close(self) -> None:
        self._landmarker.close()

    def hand_center_x(self, frame_bgr: np.ndarray, timestamp_ms: int) -> int | None:
        rgb = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2RGB)
        if not rgb.flags["C_CONTIGUOUS"]:
            rgb = np.ascontiguousarray(rgb)
        mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
        result = self._landmarker.detect_for_video(mp_image, timestamp_ms)
        if not result.hand_landmarks:
            return None
        lm = result.hand_landmarks[0]
        xs = np.array([p.x for p in lm], dtype=np.float64)
        cx_norm = float(np.mean(xs))
        return int(np.clip(cx_norm, 0.0, 1.0) * PROC_W)


def map_hand_to_paddle_x(cx: int, frame_w: int) -> float:
    t = cx / float(frame_w)
    center = t * SCREEN_W
    half = PADDLE_W / 2
    return float(np.clip(center, half, SCREEN_W - half))


class Ball:
    """speeds[0]=ball, speeds[1]=ai paddle step — mutated from main for live difficulty."""

    def __init__(self, speeds: list[float]) -> None:
        self._sp = speeds
        self.x = SCREEN_W / 2
        self.y = SCREEN_H / 2
        self.vx = 0.0
        self.vy = 0.0
        self.reset(random.choice((-1, 1)))

    def reset(self, direction_y: int) -> None:
        self.x = SCREEN_W / 2
        self.y = SCREEN_H / 2
        angle = random.uniform(-0.55, 0.55)
        s = self._sp[0]
        self.vx = s * math.sin(angle) * random.choice((-1, 1))
        self.vy = s * math.cos(angle) * direction_y

    def rect(self) -> pygame.Rect:
        r = BALL_RADIUS
        return pygame.Rect(int(self.x - r), int(self.y - r), r * 2, r * 2)

    def update(self) -> None:
        self.x += self.vx
        self.y += self.vy


def clamp_paddle_center(cx: float) -> float:
    half = PADDLE_W / 2
    return float(np.clip(cx, half, SCREEN_W - half))


def blend_preview(enhanced_bgr: np.ndarray, mask: np.ndarray, show_mask: bool) -> np.ndarray:
    """Side-by-side or overlay preview for Pygame thumbnail (BGR)."""
    small_e = cv2.resize(enhanced_bgr, (120, 90))
    if show_mask:
        m = cv2.resize(mask, (120, 90))
        m_color = cv2.cvtColor(m, cv2.COLOR_GRAY2BGR)
        return np.hstack([small_e, m_color])
    return small_e


def main() -> None:
    pygame.init()
    pygame.display.set_caption("Gesture Ping-Pong — OpenCV · MediaPipe · Pygame")
    screen = pygame.display.set_mode((SCREEN_W, SCREEN_H))
    clock = pygame.time.Clock()
    font_big = pygame.font.SysFont("consolas", 42)
    font_small = pygame.font.SysFont("consolas", 20)

    model_path = ensure_hand_model()
    tracker = HandTracker(model_path)

    cap = cv2.VideoCapture(0)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)

    # [0] = ball speed, [1] = AI paddle tracking speed (scaled together in-game)
    speed_state: list[float] = [BALL_SPEED, AI_SPEED]
    ball = Ball(speed_state)
    player_center = float(SCREEN_W / 2)
    ai_center = SCREEN_W / 2
    score_player = 0
    score_ai = 0
    paused = False
    game_over = False
    winner: str | None = None
    show_mask_preview = True

    running = True
    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    running = False
                if event.key == pygame.K_r and game_over:
                    score_player = score_ai = 0
                    game_over = False
                    winner = None
                    ball.reset(random.choice((-1, 1)))
                if event.key == pygame.K_SPACE:
                    paused = not paused
                if event.key == pygame.K_v:
                    show_mask_preview = not show_mask_preview
                if event.key in (pygame.K_RIGHTBRACKET, pygame.K_EQUALS, pygame.K_PLUS):
                    speed_state[0] = min(16.0, speed_state[0] + 0.75)
                    speed_state[1] = min(24.0, speed_state[0] * 1.28)
                if event.key in (pygame.K_LEFTBRACKET, pygame.K_MINUS):
                    speed_state[0] = max(3.0, speed_state[0] - 0.75)
                    speed_state[1] = min(24.0, max(4.0, speed_state[0] * 1.28))

        ok, frame = cap.read()
        if not ok:
            frame = np.zeros((PROC_H, PROC_W, 3), dtype=np.uint8)
        frame = cv2.flip(frame, 1)
        proc_bgr, skin_mask = preprocess_frame(frame)
        ts = pygame.time.get_ticks()
        cx_lm = tracker.hand_center_x(proc_bgr, ts)
        cx = hand_center_x_from_mask(skin_mask, cx_lm)

        if cx is not None:
            target = map_hand_to_paddle_x(cx, PROC_W)
            player_center = float(
                np.interp(PADDLE_SMOOTH, np.array([0.0, 1.0]), np.array([player_center, target]))
            )
        else:
            mid = SCREEN_W / 2
            player_center = float(np.interp(0.04, np.array([0.0, 1.0]), np.array([player_center, mid])))
        player_center = clamp_paddle_center(player_center)

        player_y = SCREEN_H - PADDLE_MARGIN_BOTTOM
        ai_y = PADDLE_MARGIN_TOP
        player_rect = pygame.Rect(
            int(player_center - PADDLE_W / 2), player_y - PADDLE_H // 2, PADDLE_W, PADDLE_H
        )
        ai_rect = pygame.Rect(int(ai_center - PADDLE_W / 2), ai_y - PADDLE_H // 2, PADDLE_W, PADDLE_H)

        if not paused and not game_over:
            target = ball.x
            ai_sp = speed_state[1]
            if ai_center < target:
                ai_center = min(ai_center + ai_sp, target)
            elif ai_center > target:
                ai_center = max(ai_center - ai_sp, target)
            ai_center = clamp_paddle_center(ai_center)
            ai_rect = pygame.Rect(int(ai_center - PADDLE_W / 2), ai_y - PADDLE_H // 2, PADDLE_W, PADDLE_H)

            ball.update()
            br = ball.rect()

            if br.left <= 0:
                ball.x = BALL_RADIUS
                ball.vx *= -1
            elif br.right >= SCREEN_W:
                ball.x = SCREEN_W - BALL_RADIUS
                ball.vx *= -1

            if ball.vy < 0 and br.colliderect(ai_rect) and br.centery > ai_rect.centery:
                ball.vy = abs(ball.vy)
                offset = (ball.x - ai_rect.centerx) / (PADDLE_W / 2)
                ball.vx += offset * 2.5

            if ball.vy > 0 and br.colliderect(player_rect) and br.centery < player_rect.centery:
                ball.vy = -abs(ball.vy)
                offset = (ball.x - player_rect.centerx) / (PADDLE_W / 2)
                ball.vx += offset * 2.5

            if br.top < 0:
                score_player += 1
                if score_player >= WIN_SCORE:
                    game_over = True
                    winner = "You win!"
                else:
                    ball.reset(1)

            if br.bottom > SCREEN_H:
                score_ai += 1
                if score_ai >= WIN_SCORE:
                    game_over = True
                    winner = "AI wins!"
                else:
                    ball.reset(-1)

        screen.fill((12, 18, 32))
        pygame.draw.aaline(screen, (60, 80, 110), (0, SCREEN_H // 2), (SCREEN_W, SCREEN_H // 2))
        pygame.draw.rect(screen, (120, 200, 255), player_rect, border_radius=4)
        pygame.draw.rect(screen, (255, 140, 120), ai_rect, border_radius=4)
        pygame.draw.circle(screen, (240, 240, 255), (int(ball.x), int(ball.y)), BALL_RADIUS)

        score_s = font_big.render(f"{score_ai}   {score_player}", True, (200, 210, 230))
        screen.blit(score_s, (SCREEN_W // 2 - score_s.get_width() // 2, 12))

        hint = font_small.render(
            "Hand: paddle  |  SPACE  |  ESC  |  R  |  V mask  |  [ ] speed",
            True,
            (140, 150, 170),
        )
        screen.blit(hint, (12, SCREEN_H - 28))
        sp_lbl = font_small.render(
            f"ball {speed_state[0]:.1f}  ai {speed_state[1]:.1f}  ( [ slower  ] faster )",
            True,
            (100, 180, 200),
        )
        screen.blit(sp_lbl, (SCREEN_W - sp_lbl.get_width() - 8, 52))

        if paused:
            ov = font_big.render("PAUSED", True, (255, 220, 100))
            screen.blit(ov, (SCREEN_W // 2 - ov.get_width() // 2, SCREEN_H // 2 - 40))
        if game_over and winner:
            ov = font_big.render(winner, True, (255, 230, 180))
            screen.blit(ov, (SCREEN_W // 2 - ov.get_width() // 2, SCREEN_H // 2 - 20))
            r = font_small.render("Press R to play again", True, (200, 200, 200))
            screen.blit(r, (SCREEN_W // 2 - r.get_width() // 2, SCREEN_H // 2 + 30))

        prev_bgr = blend_preview(proc_bgr, skin_mask, show_mask_preview)
        ph, pw = prev_bgr.shape[:2]
        thumb = cv2.cvtColor(prev_bgr, cv2.COLOR_BGR2RGB)
        surf = pygame.image.frombuffer(thumb.tobytes(), (pw, ph), "RGB")
        px = SCREEN_W - pw - 8
        py = SCREEN_H - ph - 36
        screen.blit(surf, (px, py))
        cam_lbl = font_small.render("CV preview (L=enhanced R=skin mask)" if show_mask_preview else "CV preview", True, (160, 170, 190))
        screen.blit(cam_lbl, (px, py - 22))

        pygame.display.flip()
        clock.tick(FPS)

    tracker.close()
    cap.release()
    pygame.quit()


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        pygame.quit()
        sys.exit(0)

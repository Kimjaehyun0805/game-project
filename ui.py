import pygame


def draw_hearts(surf, hp, max_hp):
    heart_size = 20
    spacing = 4
    for i in range(max_hp):
        x = 10 + i * (heart_size + spacing)
        y = 10
        color = (220, 50, 80) if i < hp else (120, 120, 120)

        r = heart_size // 4
        pygame.draw.circle(surf, color, (x + r, y + r), r)
        pygame.draw.circle(surf, color, (x + heart_size - r, y + r), r)
        points = [
            (x, y + r),
            (x + heart_size, y + r),
            (x + heart_size // 2, y + heart_size)
        ]
        pygame.draw.polygon(surf, color, points)

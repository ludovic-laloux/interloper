import pygame


class World:
    def __init__(self, screen_width, screen_height, width=3000, height=2000):
        self.surface = pygame.Surface((width, height))
        self.rect = self.surface.get_rect()
        self.offset = pygame.Vector2()

        self.surface.fill("salmon")

        # Grid lines, so you can see the camera moving.
        for x in range(0, width, 200):
            pygame.draw.line(self.surface, "white", (x, 0), (x, height))
        for y in range(0, height, 200):
            pygame.draw.line(self.surface, "white", (0, y), (width, y))

        self.screen_width = screen_width
        self.screen_height = screen_height

    def update_camera(self, target_rect):
        self.offset.x = target_rect.centerx - self.screen_width / 2
        self.offset.y = target_rect.centery - self.screen_height / 2

        self.offset.x = max(0, min(self.offset.x, self.rect.width - self.screen_width))
        self.offset.y = max(0, min(self.offset.y, self.rect.height - self.screen_height))

    def draw(self, screen):
        screen.blit(
            self.surface,
            (-round(self.offset.x), -round(self.offset.y)),
        )


class Player:
    def __init__(self, world):
        self.surf = pygame.Surface((20, 20))
        self.surf.fill("black")
        self.rect = self.surf.get_rect(center=world.rect.center)
        self.position = pygame.Vector2(self.rect.topleft)
        self.speed = 250

    def get_movement(self):
        keys = pygame.key.get_pressed()

        movement = pygame.Vector2(
            keys[pygame.K_d] - keys[pygame.K_q],
            keys[pygame.K_s] - keys[pygame.K_z],
        )

        return movement.normalize() if movement else movement

    def update(self, movement, dt, world):
        self.position += movement * self.speed * dt

        self.position.x = max(
            0, min(self.position.x, world.rect.width - self.rect.width)
        )
        self.position.y = max(
            0, min(self.position.y, world.rect.height - self.rect.height)
        )

        self.rect.topleft = (round(self.position.x), round(self.position.y))

    def draw(self, screen, offset):
        screen.blit(
            self.surf,
            (self.rect.x - round(offset.x), self.rect.y - round(offset.y)),
        )


class Missions:
    def __init__(self):
        self.goal_center = pygame.Vector2(2500, 1500)
        self.goal_radius = 30
        self.goal_visible = True
        self.complete = False
        self.complete_timer = 0.0
        self.font = pygame.font.Font(None, 40)

    def update(self, player, dt):
        if self.complete:
            if self.complete_timer > 0:
                self.complete_timer -= dt
            return

        # Circle-versus-rectangle collision, in world coordinates.
        closest_x = max(player.rect.left, min(self.goal_center.x, player.rect.right))
        closest_y = max(player.rect.top, min(self.goal_center.y, player.rect.bottom))

        distance = pygame.Vector2(
            closest_x - self.goal_center.x,
            closest_y - self.goal_center.y,
        ).length()

        if distance <= self.goal_radius:
            self.goal_visible = False
            self.complete_timer = 2.0
            self.complete = True

    def draw(self, screen, offset):
        if self.goal_visible:
            pygame.draw.circle(
                screen,
                "white",
                (
                    round(self.goal_center.x - offset.x),
                    round(self.goal_center.y - offset.y),
                ),
                self.goal_radius,
                width=3,
            )

    def draw_ui(self, screen):
        if self.complete_timer > 0:
            text = self.font.render("MISSION COMPLETE!", True, "white")
            screen.blit(text, (30, 30))
        elif not self.complete:
            text = self.font.render("WALK TO THE MARKED LOCATION", True, "white")
            screen.blit(text, (30, 30))


class Game:
    def __init__(self):
        pygame.init()

        self.screen_width = 1280
        self.screen_height = 720
        self.screen = pygame.display.set_mode(
            (self.screen_width, self.screen_height),
            pygame.NOFRAME,
        )
        pygame.mouse.set_visible(False)

        self.clock = pygame.time.Clock()
        self.running = True

        self.world = World(self.screen_width, self.screen_height)
        self.player = Player(self.world)
        self.missions = Missions()

    def handle_events(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
            elif event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                self.running = False

    def update(self, dt):
        movement = self.player.get_movement()
        self.player.update(movement, dt, self.world)
        self.world.update_camera(self.player.rect)
        self.missions.update(self.player, dt)

    def draw(self):
        self.world.draw(self.screen)
        self.player.draw(self.screen, self.world.offset)
        self.missions.draw(self.screen, self.world.offset)
        self.missions.draw_ui(self.screen)

        pygame.display.update()

    def run(self):
        while self.running:
            dt = self.clock.tick(120) / 1000

            self.handle_events()
            self.update(dt)
            self.draw()

        pygame.quit()


if __name__ == "__main__":
    game = Game()
    game.run()
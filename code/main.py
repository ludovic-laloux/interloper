import pygame, sys
from pytmx.util_pygame import load_pygame


class World:
    def __init__(self, screen_width, screen_height, tmx_data):
        width = tmx_data.width * tmx_data.tilewidth
        height = tmx_data.height * tmx_data.tileheight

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

        for layer in tmx_data.visible_layers:
            if hasattr(layer, "data"):
                for x, y, surf in layer.tiles():
                    self.surface.blit(surf, (x * tmx_data.tilewidth, y * tmx_data.tileheight))

        solid = pygame.Surface((width, height), pygame.SRCALPHA)  # transparent

        for obj in tmx_data.objects:
            if obj.type == "ground" and obj.image:
                self.surface.blit(obj.image, (obj.x, obj.y))

            if obj.type == "shape":
                if obj.name == "marker":
                    pygame.draw.circle(solid, "white", (obj.x, obj.y), 2)
                elif obj.name == "rectangle":
                    pygame.draw.rect(solid, "white", (obj.x, obj.y, obj.width, obj.height))
                elif obj.name == "ellipse":
                    pygame.draw.ellipse(solid, "white", (obj.x, obj.y, obj.width, obj.height))
                elif obj.name == "polygon":
                    pygame.draw.polygon(solid, "white", [(p.x, p.y) for p in obj.points])

        self.surface.blit(solid, (0, 0))

        # zoom in: the screen shows only part of the map
        zoom = max(5, screen_width / width, screen_height / height)
        self.surface = pygame.transform.scale(
            self.surface, (round(width * zoom), round(height * zoom))
        )
        self.rect = self.surface.get_rect()

        self.mask = pygame.mask.from_surface(
            pygame.transform.scale(solid, self.rect.size)
        )

        self.trees = []
        for obj in tmx_data.objects:
            if obj.name == "tree" and obj.image:
                image = pygame.transform.scale(
                    obj.image,
                    (round(obj.image.get_width() * zoom), round(obj.image.get_height() * zoom)),
                )
                rect = image.get_rect(topleft=(round(obj.x * zoom), round(obj.y * zoom)))
                self.trees.append((image, rect))

                props = tmx_data.get_tile_properties_by_gid(obj.gid) or {}
                for box in props.get("colliders", []):
                    trunk = pygame.Rect(
                        rect.x + round(box.x * zoom),
                        rect.y + round(box.y * zoom),
                        round(box.width * zoom),
                        round(box.height * zoom),
                    )
                    self.mask.draw(pygame.mask.Mask(trunk.size, fill=True), trunk.topleft)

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
        self.sprinting = False
        self.mask = pygame.mask.Mask(self.rect.size, fill=True)

    def get_movement(self):
        keys = pygame.key.get_pressed()
        self.sprinting = keys[pygame.K_LSHIFT] or keys[pygame.K_RSHIFT]

        movement = pygame.Vector2(
            keys[pygame.K_d] - keys[pygame.K_q],
            keys[pygame.K_s] - keys[pygame.K_z],
        )

        return movement.normalize() if movement else movement
    
    def update(self, movement, dt, world):
        speed = self.speed * (2.4 if self.sprinting else 1.0)
        step = movement * speed * dt

        # One axis at a time, so you can slide along walls.
        self.move(step.x, 0, world)
        self.move(0, step.y, world)

    def move(self, dx, dy, world):
        old_position = self.position.copy()

        self.position.x = max(0, min(self.position.x + dx, world.rect.width - self.rect.width))
        self.position.y = max(0, min(self.position.y + dy, world.rect.height - self.rect.height))
        self.rect.topleft = (round(self.position.x), round(self.position.y))

        if world.mask.overlap(self.mask, self.rect.topleft):
            self.position = old_position
            self.rect.topleft = (round(old_position.x), round(old_position.y))
            
    def draw(self, screen, offset):
        screen.blit(
            self.surf,
            (self.rect.x - round(offset.x), self.rect.y - round(offset.y)),
        )

class Missions:
    def __init__(self):
        self.goal_center = pygame.Vector2(1200, 700)
        self.goal_radius = 50
        self.goal_visible = True
        self.complete = False
        self.complete_timer = 0.0
        self.font = pygame.font.Font(None, 60)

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
                "black",
                (
                    round(self.goal_center.x - offset.x),
                    round(self.goal_center.y - offset.y),
                ),
                self.goal_radius,
                width=5,
            )

    def draw_ui(self, screen):
        if self.complete_timer > 0:
            text = self.font.render("MISSION COMPLETE!", True, "black")
            text.set_alpha(180)
            screen.blit(text, text.get_rect(topleft= (30,30)))
        elif not self.complete:
            text = self.font.render("WALK TO THE MARKED LOCATION", True, "black")
            text.set_alpha(180)
            screen.blit(text, text.get_rect(topleft= (30,30)))

class Game:
    def __init__(self):
        pygame.init()

        self.screen_width = 1280
        self.screen_height = 720
        self.screen = pygame.display.set_mode(
            (self.screen_width, self.screen_height),
            pygame.NOFRAME
        )
        pygame.mouse.set_visible(False)

        self.clock = pygame.time.Clock()
        self.running = True

        tmx_data = load_pygame("../data/tmx/world.tmx")

        self.world = World(self.screen_width, self.screen_height, tmx_data)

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
        offset = self.world.offset
        self.screen.fill("black")
        self.world.draw(self.screen)
        self.missions.draw(self.screen, offset)

        items = self.world.trees + [(self.player.surf, self.player.rect)]
        for image, rect in sorted(items, key=lambda item: item[1].bottom):
            self.screen.blit(image, rect.move(-round(offset.x), -round(offset.y)))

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
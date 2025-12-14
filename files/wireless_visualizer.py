"""
Wireless Robot Visualizer - Pygame frontend for 2D position tracking
Shows robot position in 2D space using encoder-based odometry
"""

import pygame
import sys
import math
from wireless_backend import WirelessRobotBackend, RobotState
import time


class WirelessRobotVisualizer:
    """Pygame visualization for wireless robot 2D tracking"""
    
    def __init__(self, backend: WirelessRobotBackend):
        """
        Initialize visualizer
        
        Args:
            backend: WirelessRobotBackend instance
        """
        self.backend = backend
        
        # Pygame setup
        pygame.init()
        self.width = 1200
        self.height = 800
        self.screen = pygame.display.set_mode((self.width, self.height))
        pygame.display.set_caption("Wireless Robot 2D Position Tracker")
        self.clock = pygame.time.Clock()
        
        # Colors
        self.BLACK = (0, 0, 0)
        self.WHITE = (255, 255, 255)
        self.GREEN = (0, 255, 0)
        self.RED = (255, 0, 0)
        self.BLUE = (0, 150, 255)
        self.YELLOW = (255, 255, 0)
        self.GRAY = (100, 100, 100)
        self.DARK_GRAY = (50, 50, 50)
        self.ORANGE = (255, 165, 0)
        self.CYAN = (0, 255, 255)
        
        # Fonts
        self.font_large = pygame.font.Font(None, 48)
        self.font_medium = pygame.font.Font(None, 32)
        self.font_small = pygame.font.Font(None, 24)
        
        # 2D map settings
        self.map_width = 800
        self.map_height = 600
        self.map_x = 20
        self.map_y = 20
        self.map_center_x = self.map_x + self.map_width // 2
        self.map_center_y = self.map_y + self.map_height // 2
        
        # Scale: pixels per mm
        self.scale = 0.5  # 0.5 pixels per mm (adjustable with mouse wheel)
        self.min_scale = 0.1
        self.max_scale = 2.0
        
        # Robot visualization
        self.robot_width = 30  # pixels
        self.robot_height = 40
        
        # Position history (trail)
        self.position_history = []
        self.max_history = 500
        
        # Key press tracking
        self.keys_pressed = {
            'w': False, 's': False, 'a': False, 'd': False,
            'e': False, 'r': False, 'c': False, 'v': False
        }
        
        # View offset (for panning)
        self.view_offset_x = 0
        self.view_offset_y = 0
        self.panning = False
        self.pan_start = None
    
    def world_to_screen(self, x: float, y: float) -> tuple:
        """
        Convert world coordinates (mm) to screen coordinates (pixels)
        
        Args:
            x: X position in mm
            y: Y position in mm
            
        Returns:
            Tuple of (screen_x, screen_y)
        """
        screen_x = self.map_center_x + (x * self.scale) + self.view_offset_x
        screen_y = self.map_center_y - (y * self.scale) + self.view_offset_y  # Invert Y
        return int(screen_x), int(screen_y)
    
    def draw_grid(self):
        """Draw reference grid in map area"""
        # Draw map border
        pygame.draw.rect(self.screen, self.WHITE, 
                        (self.map_x, self.map_y, self.map_width, self.map_height), 2)
        
        # Grid spacing (100mm = 10cm)
        grid_spacing_mm = 100
        grid_spacing_px = grid_spacing_mm * self.scale
        
        if grid_spacing_px > 20:  # Only draw if visible
            # Vertical lines
            origin_screen_x, _ = self.world_to_screen(0, 0)
            start_x = origin_screen_x % grid_spacing_px
            
            for i in range(int(self.map_width / grid_spacing_px) + 2):
                x = self.map_x + start_x + i * grid_spacing_px
                if self.map_x <= x <= self.map_x + self.map_width:
                    pygame.draw.line(self.screen, self.DARK_GRAY,
                                   (x, self.map_y),
                                   (x, self.map_y + self.map_height), 1)
            
            # Horizontal lines
            _, origin_screen_y = self.world_to_screen(0, 0)
            start_y = origin_screen_y % grid_spacing_px
            
            for i in range(int(self.map_height / grid_spacing_px) + 2):
                y = self.map_y + start_y + i * grid_spacing_px
                if self.map_y <= y <= self.map_y + self.map_height:
                    pygame.draw.line(self.screen, self.DARK_GRAY,
                                   (self.map_x, y),
                                   (self.map_x + self.map_width, y), 1)
        
        # Draw origin axes
        origin_x, origin_y = self.world_to_screen(0, 0)
        
        # X axis (red)
        if self.map_y <= origin_y <= self.map_y + self.map_height:
            pygame.draw.line(self.screen, self.RED,
                           (self.map_x, origin_y),
                           (self.map_x + self.map_width, origin_y), 2)
        
        # Y axis (green)
        if self.map_x <= origin_x <= self.map_x + self.map_width:
            pygame.draw.line(self.screen, self.GREEN,
                           (origin_x, self.map_y),
                           (origin_x, self.map_y + self.map_height), 2)
        
        # Draw origin point
        if (self.map_x <= origin_x <= self.map_x + self.map_width and
            self.map_y <= origin_y <= self.map_y + self.map_height):
            pygame.draw.circle(self.screen, self.YELLOW, (origin_x, origin_y), 5)
    
    def draw_position_trail(self):
        """Draw the robot's position history trail"""
        if len(self.position_history) < 2:
            return
        
        for i in range(1, len(self.position_history)):
            x1, y1 = self.world_to_screen(self.position_history[i-1][0], 
                                         self.position_history[i-1][1])
            x2, y2 = self.world_to_screen(self.position_history[i][0], 
                                         self.position_history[i][1])
            
            # Check if points are within map bounds
            if (self.map_x <= x1 <= self.map_x + self.map_width and
                self.map_y <= y1 <= self.map_y + self.map_height and
                self.map_x <= x2 <= self.map_x + self.map_width and
                self.map_y <= y2 <= self.map_y + self.map_height):
                
                # Fade older trail points
                alpha = int(255 * (i / len(self.position_history)))
                color = (0, alpha, 255)
                pygame.draw.line(self.screen, color, (x1, y1), (x2, y2), 2)
    
    def draw_robot(self, state: RobotState):
        """
        Draw robot at current position
        
        Args:
            state: Current robot state
        """
        # Get screen position
        screen_x, screen_y = self.world_to_screen(state.x_position, state.y_position)
        
        # Check if robot is within visible area
        if not (self.map_x <= screen_x <= self.map_x + self.map_width and
                self.map_y <= screen_y <= self.map_y + self.map_height):
            return
        
        # Calculate robot corners based on heading
        angle = state.heading
        
        # Define robot shape (rectangle with direction arrow)
        half_width = self.robot_width / 2
        half_height = self.robot_height / 2
        
        # Robot body corners (before rotation)
        corners = [
            (-half_width, -half_height),  # Back left
            (half_width, -half_height),   # Back right
            (half_width, half_height),    # Front right
            (-half_width, half_height),   # Front left
        ]
        
        # Rotate and translate corners
        rotated_corners = []
        for x, y in corners:
            # Rotate
            rx = x * math.cos(angle) - y * math.sin(angle)
            ry = x * math.sin(angle) + y * math.cos(angle)
            # Translate
            rotated_corners.append((screen_x + rx, screen_y - ry))  # Invert Y
        
        # Draw robot body
        pygame.draw.polygon(self.screen, self.BLUE, rotated_corners)
        pygame.draw.polygon(self.screen, self.WHITE, rotated_corners, 2)
        
        # Draw direction arrow
        arrow_length = self.robot_height * 0.6
        arrow_x = screen_x + arrow_length * math.cos(angle)
        arrow_y = screen_y - arrow_length * math.sin(angle)  # Invert Y
        pygame.draw.line(self.screen, self.YELLOW, 
                        (screen_x, screen_y), 
                        (arrow_x, arrow_y), 3)
        
        # Draw arrow head
        arrow_head_length = 10
        arrow_head_angle = 0.5
        
        left_x = arrow_x - arrow_head_length * math.cos(angle + arrow_head_angle)
        left_y = arrow_y + arrow_head_length * math.sin(angle + arrow_head_angle)
        right_x = arrow_x - arrow_head_length * math.cos(angle - arrow_head_angle)
        right_y = arrow_y + arrow_head_length * math.sin(angle - arrow_head_angle)
        
        pygame.draw.polygon(self.screen, self.YELLOW, 
                          [(arrow_x, arrow_y), (left_x, left_y), (right_x, right_y)])
        
        # Draw center point
        pygame.draw.circle(self.screen, self.RED, (screen_x, screen_y), 3)
    
    def draw_info_panel(self, state: RobotState):
        """Draw information panel with robot state"""
        panel_x = self.map_x + self.map_width + 20
        panel_y = 20
        panel_width = self.width - panel_x - 20
        panel_height = 500
        
        # Background panel
        panel_rect = pygame.Rect(panel_x, panel_y, panel_width, panel_height)
        pygame.draw.rect(self.screen, (30, 30, 30), panel_rect)
        pygame.draw.rect(self.screen, self.WHITE, panel_rect, 2)
        
        y_offset = panel_y + 20
        line_height = 35
        
        # Title
        title = self.font_medium.render("Robot State", True, self.WHITE)
        self.screen.blit(title, (panel_x + 10, y_offset))
        y_offset += 50
        
        # Position
        pos_text = self.font_small.render(
            f"X: {state.x_position:.1f} mm", True, self.WHITE)
        self.screen.blit(pos_text, (panel_x + 10, y_offset))
        y_offset += line_height
        
        pos_text = self.font_small.render(
            f"Y: {state.y_position:.1f} mm", True, self.WHITE)
        self.screen.blit(pos_text, (panel_x + 10, y_offset))
        y_offset += line_height
        
        # Heading
        heading_deg = math.degrees(state.heading) % 360
        heading_text = self.font_small.render(
            f"Heading: {heading_deg:.1f}°", True, self.WHITE)
        self.screen.blit(heading_text, (panel_x + 10, y_offset))
        y_offset += line_height
        
        # Distance from origin
        distance = math.sqrt(state.x_position**2 + state.y_position**2)
        dist_text = self.font_small.render(
            f"Distance: {distance:.1f} mm", True, self.WHITE)
        self.screen.blit(dist_text, (panel_x + 10, y_offset))
        y_offset += line_height + 10
        
        # Encoders
        enc_text = self.font_small.render("Encoders:", True, self.CYAN)
        self.screen.blit(enc_text, (panel_x + 10, y_offset))
        y_offset += line_height
        
        left_enc = self.font_small.render(
            f"  Left: {state.left_encoder}", True, self.WHITE)
        self.screen.blit(left_enc, (panel_x + 10, y_offset))
        y_offset += line_height
        
        right_enc = self.font_small.render(
            f"  Right: {state.right_encoder}", True, self.WHITE)
        self.screen.blit(right_enc, (panel_x + 10, y_offset))
        y_offset += line_height + 10
        
        # Scale
        scale_text = self.font_small.render(
            f"Scale: {self.scale:.2f} px/mm", True, self.WHITE)
        self.screen.blit(scale_text, (panel_x + 10, y_offset))
        y_offset += line_height
        
        # Last update time
        if state.last_update > 0:
            time_ago = time.time() - state.last_update
            time_color = self.GREEN if time_ago < 1 else self.YELLOW if time_ago < 3 else self.RED
            time_text = self.font_small.render(
                f"Updated: {time_ago:.1f}s ago", True, time_color)
            self.screen.blit(time_text, (panel_x + 10, y_offset))
    
    def draw_controls(self):
        """Draw control instructions"""
        panel_x = self.map_x + self.map_width + 20
        panel_y = 540
        panel_width = self.width - panel_x - 20
        panel_height = 240
        
        # Background panel
        panel_rect = pygame.Rect(panel_x, panel_y, panel_width, panel_height)
        pygame.draw.rect(self.screen, (30, 30, 30), panel_rect)
        pygame.draw.rect(self.screen, self.WHITE, panel_rect, 2)
        
        y_offset = panel_y + 20
        line_height = 30
        
        # Title
        title = self.font_medium.render("Controls", True, self.WHITE)
        self.screen.blit(title, (panel_x + 10, y_offset))
        y_offset += 45
        
        # Controls list
        controls = [
            ("WASD", "Move", any([self.keys_pressed['w'], self.keys_pressed['a'], 
                                 self.keys_pressed['s'], self.keys_pressed['d']])),
            ("E/R", "Arm", self.keys_pressed['e'] or self.keys_pressed['r']),
            ("C/V", "Neck", self.keys_pressed['c'] or self.keys_pressed['v']),
            ("0", "Reset Pos", False),
            ("Wheel", "Zoom", False),
            ("ESC", "Exit", False)
        ]
        
        for key, desc, pressed in controls:
            color = self.GREEN if pressed else self.WHITE
            text = self.font_small.render(f"{key}: {desc}", True, color)
            self.screen.blit(text, (panel_x + 10, y_offset))
            y_offset += line_height
    
    def draw_connection_status(self):
        """Draw connection status indicator"""
        status_text = "CONNECTED" if self.backend.is_connected() else "DISCONNECTED"
        status_color = self.GREEN if self.backend.is_connected() else self.RED
        
        text = self.font_small.render(status_text, True, status_color)
        text_rect = text.get_rect(center=(self.map_center_x, self.height - 20))
        self.screen.blit(text, text_rect)
    
    def handle_input(self):
        """Handle keyboard and mouse input"""
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return False
            
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    return False
                
                # Movement controls
                elif event.key == pygame.K_w:
                    self.keys_pressed['w'] = True
                    self.backend.send_command('W')
                elif event.key == pygame.K_s:
                    self.keys_pressed['s'] = True
                    self.backend.send_command('S')
                elif event.key == pygame.K_a:
                    self.keys_pressed['a'] = True
                    self.backend.send_command('A')
                elif event.key == pygame.K_d:
                    self.keys_pressed['d'] = True
                    self.backend.send_command('D')
                
                # Arm controls
                elif event.key == pygame.K_e:
                    self.keys_pressed['e'] = True
                    self.backend.send_command('E')
                elif event.key == pygame.K_r:
                    self.keys_pressed['r'] = True
                    self.backend.send_command('R')
                
                # Neck controls
                elif event.key == pygame.K_c:
                    self.keys_pressed['c'] = True
                    self.backend.send_command('C')
                elif event.key == pygame.K_v:
                    self.keys_pressed['v'] = True
                    self.backend.send_command('V')
                
                # Reset position
                elif event.key == pygame.K_0:
                    self.backend.reset_position()
                    self.position_history.clear()
            
            elif event.type == pygame.KEYUP:
                # Stop movement when keys released
                if event.key == pygame.K_w:
                    self.keys_pressed['w'] = False
                    if not any([self.keys_pressed['s'], self.keys_pressed['a'], 
                              self.keys_pressed['d']]):
                        self.backend.send_command('X')
                elif event.key == pygame.K_s:
                    self.keys_pressed['s'] = False
                    if not any([self.keys_pressed['w'], self.keys_pressed['a'], 
                              self.keys_pressed['d']]):
                        self.backend.send_command('X')
                elif event.key == pygame.K_a:
                    self.keys_pressed['a'] = False
                    if not any([self.keys_pressed['w'], self.keys_pressed['s'], 
                              self.keys_pressed['d']]):
                        self.backend.send_command('X')
                elif event.key == pygame.K_d:
                    self.keys_pressed['d'] = False
                    if not any([self.keys_pressed['w'], self.keys_pressed['s'], 
                              self.keys_pressed['a']]):
                        self.backend.send_command('X')
                
                # Release arm/neck controls
                elif event.key == pygame.K_e:
                    self.keys_pressed['e'] = False
                elif event.key == pygame.K_r:
                    self.keys_pressed['r'] = False
                elif event.key == pygame.K_c:
                    self.keys_pressed['c'] = False
                elif event.key == pygame.K_v:
                    self.keys_pressed['v'] = False
            
            # Mouse wheel for zooming
            elif event.type == pygame.MOUSEWHEEL:
                old_scale = self.scale
                self.scale += event.y * 0.05
                self.scale = max(self.min_scale, min(self.max_scale, self.scale))
        
        return True
    
    def update_position_history(self, state: RobotState):
        """Update position history trail"""
        self.position_history.append((state.x_position, state.y_position))
        
        # Limit history length
        if len(self.position_history) > self.max_history:
            self.position_history.pop(0)
    
    def run(self):
        """Main visualization loop"""
        running = True
        
        while running:
            # Handle input
            running = self.handle_input()
            
            # Get current state
            state = self.backend.get_state()
            
            # Update position history
            if state.last_update > 0:
                self.update_position_history(state)
            
            # Clear screen
            self.screen.fill(self.BLACK)
            
            # Draw components
            self.draw_grid()
            self.draw_position_trail()
            self.draw_robot(state)
            self.draw_info_panel(state)
            self.draw_controls()
            self.draw_connection_status()
            
            # Update display
            pygame.display.flip()
            self.clock.tick(60)  # 60 FPS
        
        # Cleanup
        pygame.quit()


def main():
    """Main entry point"""
    print("=" * 60)
    print("  WIRELESS ROBOT 2D POSITION TRACKER")
    print("=" * 60)
    print()
    
    # Create backend
    backend = WirelessRobotBackend(port = '/dev/ttyACM0')
    
    # Connect to controller
    print("Connecting to controller Arduino...")
    if not backend.connect():
        print("Failed to connect to controller!")
        print("Please check:")
        print("  1. Controller Arduino is connected via USB")
        print("  2. Correct port is selected")
        print("  3. Controller sketch is uploaded")
        print("  4. Robot is powered on")
        sys.exit(1)
    
    print("Connected successfully!")
    print("Starting visualization...")
    print()
    time.sleep(1)
    
    # Create and run visualizer
    try:
        visualizer = WirelessRobotVisualizer(backend)
        visualizer.run()
    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()
    finally:
        backend.disconnect()
        print("Disconnected. Goodbye!")


if __name__ == "__main__":
    main()

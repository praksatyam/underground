"""
Robot Visualizer - Pygame frontend for robot state visualization
Shows robot position and movement with a simple vector display
"""

import pygame
import sys
from robot_backend import RobotBackend, RobotState
import time


class RobotVisualizer:
    """Pygame visualization for robot state"""
    
    def __init__(self, backend: RobotBackend):
        """
        Initialize visualizer
        
        Args:
            backend: RobotBackend instance
        """
        self.backend = backend
        
        # Pygame setup
        pygame.init()
        self.width = 800
        self.height = 600
        self.screen = pygame.display.set_mode((self.width, self.height))
        pygame.display.set_caption("Robot Position Visualizer")
        self.clock = pygame.time.Clock()
        
        # Colors
        self.BLACK = (0, 0, 0)
        self.WHITE = (255, 255, 255)
        self.GREEN = (0, 255, 0)
        self.RED = (255, 0, 0)
        self.BLUE = (0, 150, 255)
        self.YELLOW = (255, 255, 0)
        self.GRAY = (100, 100, 100)
        
        # Fonts
        self.font_large = pygame.font.Font(None, 48)
        self.font_medium = pygame.font.Font(None, 32)
        self.font_small = pygame.font.Font(None, 24)
        
        # Vector display settings
        self.center_x = self.width // 2
        self.center_y = self.height // 2
        self.scale_factor = 2.0  # Pixels per encoder unit
        self.max_display_position = 200  # Maximum position to display
        
        # State tracking
        self.position_history = []
        self.max_history = 100
        
        # Key press tracking
        self.keys_pressed = {'w': False, 's': False}
        
    def draw_grid(self):
        """Draw reference grid"""
        # Draw center line
        pygame.draw.line(self.screen, self.GRAY, 
                        (self.center_x, 0), 
                        (self.center_x, self.height), 2)
        
        # Draw reference marks
        for i in range(-5, 6):
            y_pos = self.center_y + (i * 50)
            if 0 <= y_pos <= self.height:
                pygame.draw.line(self.screen, self.GRAY,
                               (self.center_x - 20, y_pos),
                               (self.center_x + 20, y_pos), 1)
    
    def draw_robot_vector(self, state: RobotState):
        """Draw robot position as a vector"""
        # Calculate vertical position (inverted Y axis for display)
        vector_length = state.position * self.scale_factor
        
        # Clamp to screen boundaries
        max_length = min(self.height // 2 - 50, self.max_display_position * self.scale_factor)
        vector_length = max(-max_length, min(max_length, vector_length))
        
        # End point of vector
        end_y = self.center_y - vector_length
        
        # Choose color based on state
        if state.is_moving:
            color = self.GREEN if state.motor_state > 0 else self.RED
        else:
            color = self.YELLOW
        
        # Draw the vector arrow
        arrow_width = 30
        
        # Main line
        pygame.draw.line(self.screen, color,
                        (self.center_x, self.center_y),
                        (self.center_x, end_y), 8)
        
        # Arrow head (pointing in direction of movement)
        if abs(vector_length) > 20:
            if vector_length < 0:  # Pointing up (forward)
                arrow_points = [
                    (self.center_x, end_y),
                    (self.center_x - arrow_width, end_y + arrow_width),
                    (self.center_x + arrow_width, end_y + arrow_width)
                ]
            else:  # Pointing down (backward)
                arrow_points = [
                    (self.center_x, end_y),
                    (self.center_x - arrow_width, end_y - arrow_width),
                    (self.center_x + arrow_width, end_y - arrow_width)
                ]
            pygame.draw.polygon(self.screen, color, arrow_points)
        
        # Draw center circle
        pygame.draw.circle(self.screen, self.WHITE, 
                          (self.center_x, self.center_y), 10)
        pygame.draw.circle(self.screen, color, 
                          (self.center_x, self.center_y), 8)
        
        # Draw position indicator at end of vector
        pygame.draw.circle(self.screen, color, 
                          (self.center_x, int(end_y)), 15)
        pygame.draw.circle(self.screen, self.WHITE, 
                          (self.center_x, int(end_y)), 12)
        pygame.draw.circle(self.screen, color, 
                          (self.center_x, int(end_y)), 10)
    
    def draw_info_panel(self, state: RobotState):
        """Draw information panel with robot state"""
        # Background panel
        panel_rect = pygame.Rect(10, 10, 300, 200)
        pygame.draw.rect(self.screen, (30, 30, 30), panel_rect)
        pygame.draw.rect(self.screen, self.WHITE, panel_rect, 2)
        
        # Title
        title = self.font_medium.render("Robot State", True, self.WHITE)
        self.screen.blit(title, (20, 20))
        
        # Position
        pos_text = self.font_small.render(f"Position: {state.position}", True, self.WHITE)
        self.screen.blit(pos_text, (20, 60))
        
        # Velocity
        vel_color = self.GREEN if state.velocity > 0 else (self.RED if state.velocity < 0 else self.WHITE)
        vel_text = self.font_small.render(f"Velocity: {state.velocity}", True, vel_color)
        self.screen.blit(vel_text, (20, 90))
        
        # Motor state
        motor_states = {0: "STOPPED", 1: "FORWARD", -1: "BACKWARD"}
        motor_text = self.font_small.render(
            f"Motor: {motor_states.get(state.motor_state, 'UNKNOWN')}", 
            True, self.WHITE
        )
        self.screen.blit(motor_text, (20, 120))
        
        # Movement indicator
        move_color = self.GREEN if state.is_moving else self.RED
        move_text = self.font_small.render(
            f"Moving: {'YES' if state.is_moving else 'NO'}", 
            True, move_color
        )
        self.screen.blit(move_text, (20, 150))
        
        # Last update time
        if state.last_update > 0:
            time_ago = time.time() - state.last_update
            time_text = self.font_small.render(
                f"Updated: {time_ago:.1f}s ago", 
                True, self.WHITE
            )
            self.screen.blit(time_text, (20, 180))
    
    def draw_controls(self):
        """Draw control instructions"""
        # Background panel
        panel_rect = pygame.Rect(self.width - 310, 10, 300, 150)
        pygame.draw.rect(self.screen, (30, 30, 30), panel_rect)
        pygame.draw.rect(self.screen, self.WHITE, panel_rect, 2)
        
        # Title
        title = self.font_medium.render("Controls", True, self.WHITE)
        self.screen.blit(title, (self.width - 290, 20))
        
        # Controls
        controls = [
            ("W", "Move Forward", self.keys_pressed['w']),
            ("S", "Move Backward", self.keys_pressed['s']),
            ("ESC", "Exit", False)
        ]
        
        y_offset = 60
        for key, desc, pressed in controls:
            color = self.GREEN if pressed else self.WHITE
            text = self.font_small.render(f"{key}: {desc}", True, color)
            self.screen.blit(text, (self.width - 290, y_offset))
            y_offset += 30
    
    def draw_connection_status(self):
        """Draw connection status indicator"""
        status_text = "CONNECTED" if self.backend.is_connected() else "DISCONNECTED"
        status_color = self.GREEN if self.backend.is_connected() else self.RED
        
        text = self.font_small.render(status_text, True, status_color)
        text_rect = text.get_rect(center=(self.width // 2, self.height - 30))
        self.screen.blit(text, text_rect)
    
    def handle_input(self):
        """Handle keyboard input"""
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return False
            
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    return False
                
                elif event.key == pygame.K_w:
                    self.keys_pressed['w'] = True
                    self.backend.send_command('W')
                
                elif event.key == pygame.K_s:
                    self.keys_pressed['s'] = True
                    self.backend.send_command('S')
            
            elif event.type == pygame.KEYUP:
                if event.key == pygame.K_w:
                    self.keys_pressed['w'] = False
                    # Only stop if S is not pressed
                    if not self.keys_pressed['s']:
                        self.backend.send_command('X')
                
                elif event.key == pygame.K_s:
                    self.keys_pressed['s'] = False
                    # Only stop if W is not pressed
                    if not self.keys_pressed['w']:
                        self.backend.send_command('X')
        
        return True
    
    def run(self):
        """Main visualization loop"""
        running = True
        
        while running:
            # Handle input
            running = self.handle_input()
            
            # Get current state
            state = self.backend.get_state()
            
            # Clear screen
            self.screen.fill(self.BLACK)
            
            # Draw components
            self.draw_grid()
            self.draw_robot_vector(state)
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
    print("Robot Visualizer Starting...")
    print("=" * 50)
    
    # Create backend
    backend = RobotBackend(port = '/dev/ttyACM0')
    
    # Connect to Arduino
    print("Connecting to Arduino...")
    if not backend.connect():
        print("Failed to connect to Arduino!")
        print("Please check:")
        print("  1. Arduino is connected via USB")
        print("  2. Correct port is selected")
        print("  3. Arduino sketch is uploaded")
        sys.exit(1)
    
    print("Connected successfully!")
    print("Starting visualization...")
    time.sleep(1)
    
    # Create and run visualizer
    try:
        visualizer = RobotVisualizer(backend)
        visualizer.run()
    except Exception as e:
        print(f"Error: {e}")
    finally:
        backend.disconnect()
        print("Disconnected. Goodbye!")


if __name__ == "__main__":
    main()

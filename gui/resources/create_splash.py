import os
from PIL import Image, ImageDraw, ImageFont

def create_splash_image():
    """Create a splash screen image for the application"""
    try:
        # Create a new image with blue background
        width, height = 500, 300
        splash = Image.new('RGB', (width, height), color=(25, 118, 210))
        draw = ImageDraw.Draw(splash)
        
        # Try to get a font - use default if not available
        try:
            font_large = ImageFont.truetype("arial.ttf", 36)
            font_small = ImageFont.truetype("arial.ttf", 20)
        except IOError:
            font_large = ImageFont.load_default()
            font_small = ImageFont.load_default()
        
        # Add text
        draw.text((width/2, 100), "Bot Trading", 
                 font=font_large, fill=(255, 255, 255), anchor='mm')
        draw.text((width/2, 150), "Cryptocurrency Trading Bot", 
                 font=font_small, fill=(200, 200, 200), anchor='mm')
        draw.text((width/2, 250), "© 2024", 
                 font=font_small, fill=(180, 180, 180), anchor='mm')
        
        # Add some decorative elements
        # Draw a chart line
        points = [(50, 200), (100, 180), (150, 190), (200, 170), 
                 (250, 140), (300, 160), (350, 130), (400, 110), (450, 120)]
        draw.line(points, fill=(100, 255, 100), width=3)
        
        # Save the image
        splash.save('splash.png')
        print(f"Splash screen created at: {os.path.abspath('splash.png')}")
        
        return True
    except Exception as e:
        print(f"Error creating splash screen: {e}")
        return False

if __name__ == "__main__":
    create_splash_image()

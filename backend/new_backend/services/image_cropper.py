"""
Image Cropper Service

Crops screenshots to regions of interest for improved click accuracy:
- Given approximate coordinates, crop a focused region around the target
- Re-analyze cropped region for precise coordinates
- Map cropped coordinates back to full image
"""

import base64
import logging
from io import BytesIO
from typing import Tuple, Dict, Any, Optional

logger = logging.getLogger(__name__)

# Try to import PIL, fallback gracefully
try:
    from PIL import Image
    PIL_AVAILABLE = True
except ImportError:
    PIL_AVAILABLE = False
    logger.warning("PIL not available - image cropping will be disabled")


class CropMapping:
    """Mapping information for converting coordinates between cropped and original images."""
    
    def __init__(
        self,
        original_width: int,
        original_height: int,
        crop_left: int,
        crop_top: int,
        crop_width: int,
        crop_height: int
    ):
        self.original_width = original_width
        self.original_height = original_height
        self.crop_left = crop_left
        self.crop_top = crop_top
        self.crop_width = crop_width
        self.crop_height = crop_height
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "original_size": {"width": self.original_width, "height": self.original_height},
            "crop_region": {
                "left": self.crop_left,
                "top": self.crop_top,
                "width": self.crop_width,
                "height": self.crop_height
            },
            "offset_x_percent": (self.crop_left / self.original_width) * 100,
            "offset_y_percent": (self.crop_top / self.original_height) * 100,
            "scale_x": self.crop_width / self.original_width,
            "scale_y": self.crop_height / self.original_height
        }
    
    def cropped_to_original(self, x_percent: float, y_percent: float) -> Tuple[float, float]:
        """Convert coordinates from cropped image back to original image."""
        # Cropped percent -> cropped pixels
        cropped_x_px = x_percent / 100 * self.crop_width
        cropped_y_px = y_percent / 100 * self.crop_height
        
        # Cropped pixels -> original pixels
        original_x_px = self.crop_left + cropped_x_px
        original_y_px = self.crop_top + cropped_y_px
        
        # Original pixels -> original percent
        original_x_percent = (original_x_px / self.original_width) * 100
        original_y_percent = (original_y_px / self.original_height) * 100
        
        return original_x_percent, original_y_percent
    
    def original_to_cropped(self, x_percent: float, y_percent: float) -> Tuple[float, float]:
        """Convert coordinates from original image to cropped image."""
        # Original percent -> original pixels
        original_x_px = x_percent / 100 * self.original_width
        original_y_px = y_percent / 100 * self.original_height
        
        # Original pixels -> cropped pixels
        cropped_x_px = original_x_px - self.crop_left
        cropped_y_px = original_y_px - self.crop_top
        
        # Cropped pixels -> cropped percent
        cropped_x_percent = (cropped_x_px / self.crop_width) * 100
        cropped_y_percent = (cropped_y_px / self.crop_height) * 100
        
        return cropped_x_percent, cropped_y_percent


class ImageCropper:
    """
    Crops screenshots to regions of interest for improved accuracy.
    
    When clicking on dense UIs (like Chrome tabs), the full-screen image
    can be too large for precise coordinate detection. Cropping to a 
    focused region allows the vision model to see more detail.
    """
    
    def __init__(self):
        self.available = PIL_AVAILABLE
    
    def crop_region(
        self,
        image_data_url: str,
        center_x_percent: float,
        center_y_percent: float,
        region_size_percent: float = 25.0,
        min_region_pixels: int = 200,
        max_region_pixels: int = 800
    ) -> Tuple[str, CropMapping]:
        """
        Crop a region around the target point.
        
        Args:
            image_data_url: Base64 data URL of the full screenshot
            center_x_percent: X coordinate (0-100) to center crop around
            center_y_percent: Y coordinate (0-100) to center crop around
            region_size_percent: Size of crop region as percentage of screen (default 25%)
            min_region_pixels: Minimum region size in pixels
            max_region_pixels: Maximum region size in pixels
            
        Returns:
            Tuple of:
            - Cropped image as data URL
            - CropMapping for coordinate conversion
        """
        if not self.available:
            raise RuntimeError("PIL not available for image cropping")
        
        if not image_data_url or ',' not in image_data_url:
            raise ValueError("Invalid image data URL")
        
        try:
            # Decode base64 image
            header, data = image_data_url.split(',', 1)
            img_bytes = base64.b64decode(data)
            img = Image.open(BytesIO(img_bytes))
            width, height = img.size
            
            # Calculate region size
            region_w = int(width * region_size_percent / 100)
            region_h = int(height * region_size_percent / 100)
            
            # Clamp to min/max
            region_w = max(min_region_pixels, min(max_region_pixels, region_w))
            region_h = max(min_region_pixels, min(max_region_pixels, region_h))
            
            # Calculate center point
            center_x = int(width * center_x_percent / 100)
            center_y = int(height * center_y_percent / 100)
            
            # Calculate crop bounds (keep within image)
            left = max(0, center_x - region_w // 2)
            top = max(0, center_y - region_h // 2)
            right = min(width, left + region_w)
            bottom = min(height, top + region_h)
            
            # Adjust if we hit edges
            if right - left < region_w and left > 0:
                left = max(0, right - region_w)
            if bottom - top < region_h and top > 0:
                top = max(0, bottom - region_h)
            
            # Crop the image
            cropped = img.crop((left, top, right, bottom))
            
            # Encode back to base64
            buffer = BytesIO()
            # Use same format as input or default to PNG
            img_format = 'PNG'
            if 'jpeg' in header.lower() or 'jpg' in header.lower():
                img_format = 'JPEG'
            
            cropped.save(buffer, format=img_format, optimize=True)
            cropped_b64 = base64.b64encode(buffer.getvalue()).decode('utf-8')
            
            # Reconstruct data URL
            cropped_url = f"{header},{cropped_b64}"
            
            # Create mapping
            mapping = CropMapping(
                original_width=width,
                original_height=height,
                crop_left=left,
                crop_top=top,
                crop_width=right - left,
                crop_height=bottom - top
            )
            
            logger.info(f"Cropped image: {width}x{height} -> {right-left}x{bottom-top} around ({center_x_percent:.1f}%, {center_y_percent:.1f}%)")
            
            return cropped_url, mapping
            
        except Exception as e:
            logger.exception("Image cropping failed")
            raise RuntimeError(f"Image cropping failed: {str(e)}")
    
    def crop_for_tab_bar(
        self,
        image_data_url: str,
        approximate_x_percent: float
    ) -> Tuple[str, CropMapping]:
        """
        Special cropping for browser tab bars.
        
        Tab bars are typically at the top of the screen, so we crop
        a horizontal strip at the top.
        
        Args:
            image_data_url: Full screenshot
            approximate_x_percent: Approximate X position of target tab
            
        Returns:
            Cropped image focused on tab bar region
        """
        # Tab bars are usually in top 5-8% of screen
        # Crop a wider horizontal region but narrow vertical
        return self.crop_region(
            image_data_url,
            center_x_percent=approximate_x_percent,
            center_y_percent=4.0,  # Near top
            region_size_percent=40,  # Wider region
        )
    
    def enhance_for_verification(
        self,
        image_data_url: str,
        x_percent: float,
        y_percent: float,
        scale_factor: float = 2.0
    ) -> Tuple[str, CropMapping]:
        """
        Crop and optionally upscale a region for detailed verification.
        
        Args:
            image_data_url: Full screenshot
            x_percent, y_percent: Target coordinates
            scale_factor: How much to upscale the cropped region
            
        Returns:
            Enhanced cropped image
        """
        if not self.available:
            raise RuntimeError("PIL not available")
        
        # First crop
        cropped_url, mapping = self.crop_region(
            image_data_url, x_percent, y_percent,
            region_size_percent=15  # Smaller region for more detail
        )
        
        if scale_factor <= 1.0:
            return cropped_url, mapping
        
        # Upscale the cropped image
        try:
            header, data = cropped_url.split(',', 1)
            img_bytes = base64.b64decode(data)
            img = Image.open(BytesIO(img_bytes))
            
            new_size = (int(img.width * scale_factor), int(img.height * scale_factor))
            upscaled = img.resize(new_size, Image.Resampling.LANCZOS)
            
            buffer = BytesIO()
            upscaled.save(buffer, format='PNG', optimize=True)
            upscaled_b64 = base64.b64encode(buffer.getvalue()).decode('utf-8')
            
            return f"{header},{upscaled_b64}", mapping
            
        except Exception as e:
            logger.warning(f"Upscaling failed, returning original crop: {e}")
            return cropped_url, mapping


# Singleton instance
_cropper: Optional[ImageCropper] = None


def get_image_cropper() -> ImageCropper:
    """Get or create the image cropper singleton."""
    global _cropper
    if _cropper is None:
        _cropper = ImageCropper()
    return _cropper

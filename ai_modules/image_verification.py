from PIL import Image, UnidentifiedImageError
from PIL.ExifTags import TAGS


def analyze_image(image_path):

    try:
        # Open the uploaded image
        with Image.open(image_path) as img:

            image_format = img.format
            width, height = img.size

            # Read EXIF metadata
            exif_data = img.getexif()

            metadata = {}

            for tag_id, value in exif_data.items():
                tag_name = TAGS.get(tag_id, tag_id)
                metadata[tag_name] = str(value)

            # Check for software information
            software = metadata.get("Software", "Not available")

            # Prepare analysis result
            if software != "Not available":
                result = "Metadata available - Admin review recommended"

            elif not metadata:
                result = "No EXIF metadata - Inconclusive"

            else:
                result = "Image inspected - No software metadata found"

            return {
                "valid": True,
                "format": image_format,
                "width": width,
                "height": height,
                "software": software,
                "metadata_available": bool(metadata),
                "image_result": result
            }

    except UnidentifiedImageError:
        return {
            "valid": False,
            "image_result": "Invalid or unsupported image"
        }

    except (OSError, ValueError):
        return {
            "valid": False,
            "image_result": "Unable to inspect image"
        }
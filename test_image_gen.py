"""
Test script for Keeper character image generation via Google Gemini / Imagen
Using the new google.genai SDK
"""

import os
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY")

if not GOOGLE_API_KEY:
    print("ERROR: GOOGLE_API_KEY not found in .env")
    exit(1)

print(f"API Key loaded: {GOOGLE_API_KEY[:10]}...{GOOGLE_API_KEY[-4:]}")

# Try to import Google GenAI (new SDK)
try:
    from google import genai
    from google.genai import types
    print("google-genai package found")
except ImportError:
    print("Installing google-genai...")
    import subprocess
    subprocess.check_call(["pip", "install", "google-genai", "pillow"])
    from google import genai
    from google.genai import types

# Configure the client
client = genai.Client(api_key=GOOGLE_API_KEY)

# The Keeper base prompt
KEEPER_BASE_PROMPT = """A photorealistic cinematic portrait of an elderly woman, age 82, known as "The Keeper." Deep weathered wrinkles telling stories of decades past, grey hair pulled back in a low bun with a few loose strands. She sits in a worn wooden rocking chair on a dark wraparound porch at twilight. She wears a faded floral housedress with a thin cardigan draped over her shoulders. Her hands are weathered and strong, resting on the arms of the chair. Her expression is knowing and weighted - she has seen too much to be shocked, carries secrets without judgment. Single warm kerosene lamp casting chiaroscuro lighting, deep shadows on one side of her face. Humid Southern summer evening atmosphere. Peeling paint on porch railings visible in background. Spanish moss barely visible in the darkness beyond. Shot on Arri Alexa, shallow depth of field, 85mm lens, 8K UHD, cinematic color grading with warm amber highlights and deep shadow blacks."""

# Expression variations
EXPRESSIONS = {
    "default": "",
    "shock": "Her expression shows shock and disbelief, hand raised slightly toward her mouth, eyes wide with the weight of what she's heard.",
    "sorrow": "Her expression is deeply sorrowful, looking down, eyes glistening with unshed tears, the weight of grief visible in her face.",
    "warning": "Her expression is cautionary, leaning slightly forward, one finger raised as if to warn, intense knowing look.",
    "haunted": "Her expression is distant and haunted, staring past the camera, remembering something painful from long ago."
}

def generate_keeper_image(expression="default", seed=42, model="imagen-4.0-generate-001"):
    """Generate a Keeper image with specified expression."""

    # Build the full prompt
    expression_text = EXPRESSIONS.get(expression, "")
    if expression_text:
        # Replace the default expression with the new one
        prompt = KEEPER_BASE_PROMPT.replace(
            "Her expression is knowing and weighted - she has seen too much to be shocked, carries secrets without judgment.",
            expression_text
        )
    else:
        prompt = KEEPER_BASE_PROMPT

    print(f"\n=== Generating Keeper ({expression}) ===")
    print(f"Model: {model}")
    print(f"Seed: {seed}")

    try:
        # Generate image using Imagen
        response = client.models.generate_images(
            model=model,
            prompt=prompt,
            config=types.GenerateImagesConfig(
                number_of_images=1,
                aspect_ratio="16:9",
                safety_filter_level="BLOCK_ONLY_HIGH",
                person_generation="ALLOW_ADULT",
                seed=seed,  # Lock the seed for character consistency
            )
        )

        # Save the image
        output_dir = Path("output/test_images")
        output_dir.mkdir(parents=True, exist_ok=True)

        if response.generated_images:
            output_path = output_dir / f"keeper_{expression}_seed{seed}.png"
            response.generated_images[0].image.save(output_path)
            print(f"SUCCESS: Image saved to {output_path}")
            return output_path
        else:
            print("ERROR: No images generated")
            return None

    except Exception as e:
        print(f"ERROR: {type(e).__name__}: {e}")

        # Try alternative model if Imagen fails
        if "imagen" in model:
            print("\nTrying Nano Banana Pro model instead...")
            return generate_keeper_image_gemini(expression, prompt)

        return None


def generate_keeper_image_gemini(expression, prompt):
    """Fallback: Generate image using Gemini model with image generation capability."""

    try:
        response = client.models.generate_content(
            model="gemini-2.0-flash-exp-image-generation",
            contents=prompt,
            config=types.GenerateContentConfig(
                response_modalities=["IMAGE", "TEXT"],
            )
        )

        output_dir = Path("output/test_images")
        output_dir.mkdir(parents=True, exist_ok=True)

        for part in response.candidates[0].content.parts:
            if part.inline_data is not None:
                output_path = output_dir / f"keeper_{expression}_gemini.png"

                # Save the image data
                import base64
                image_data = part.inline_data.data
                with open(output_path, "wb") as f:
                    f.write(image_data)

                print(f"SUCCESS: Image saved to {output_path}")
                return output_path

        print("ERROR: No image in response")
        return None

    except Exception as e:
        print(f"ERROR with Gemini: {type(e).__name__}: {e}")
        return None


if __name__ == "__main__":
    print("\n" + "="*50)
    print("THE KEEPER - Image Generation Test")
    print("="*50)

    # Test default expression with Imagen 4
    result = generate_keeper_image("default", seed=42)

    if result:
        print("\n=== Testing Expression Variations ===")
        generate_keeper_image("shock", seed=42)
        generate_keeper_image("sorrow", seed=42)

    print("\n" + "="*50)
    print("Test Complete")
    print("="*50)

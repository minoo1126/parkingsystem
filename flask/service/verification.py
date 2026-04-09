import httpx

class VerificationService:
    def __init__(self):
        self.api_url = "https://example.com/verify"
        self.api_key = "YOUR_API_KEY"

    async def verify(self, image_bytes: bytes):
        try:
            files = {
                "image": ("image.jpg", image_bytes, "image/jpeg")
            }
            headers = {
                "x-api-key": self.api_key
            }

            async with httpx.AsyncClient(timeout = 10) as client:
                response = await client.post(
                    self.api_url,
                    files = files,
                    headers = headers
                )
                response.raise_for_status()
                return response.json()
        except Exception as e:
            return {
                "success": False,
                "error": str(e)
            }
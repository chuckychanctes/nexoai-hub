from dataclasses import dataclass

import httpx


@dataclass(frozen=True)
class TikTokConfig:
    open_id: str
    access_token: str
    timeout_seconds: int = 20


class TikTokClient:
    """Cliente HTTP para TikTok Content Posting API v2."""

    BASE_URL = "https://open.tiktokapis.com/v2"

    def _request(
        self,
        method: str,
        config: TikTokConfig,
        path: str,
        *,
        json_body: dict | None = None,
    ) -> dict:
        url = f"{self.BASE_URL}/{path.lstrip('/')}"
        headers = {
            "Authorization": f"Bearer {config.access_token}",
            "Content-Type": "application/json; charset=UTF-8",
        }
        with httpx.Client(timeout=config.timeout_seconds) as client:
            response = client.request(
                method,
                url,
                json=json_body,
                headers=headers,
            )
            response.raise_for_status()
            return response.json()

    def init_video_publish(
        self,
        config: TikTokConfig,
        title: str,
        video_url: str,
        privacy_level: str = "SELF_ONLY",
    ) -> dict:
        return self._request(
            "POST",
            config,
            "post/publish/video/init/",
            json_body={
                "post_info": {
                    "title": title,
                    "privacy_level": privacy_level,
                },
                "source_info": {
                    "source": "PULL_FROM_URL",
                    "video_url": video_url,
                },
            },
        )

    def get_publish_status(self, config: TikTokConfig, publish_id: str) -> dict:
        return self._request(
            "POST",
            config,
            "post/publish/status/fetch/",
            json_body={"publish_id": publish_id},
        )

    def list_videos(self, config: TikTokConfig, max_count: int = 10) -> dict:
        return self._request(
            "POST",
            config,
            "video/list/",
            json_body={"max_count": max_count},
        )

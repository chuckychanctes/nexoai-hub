from dataclasses import dataclass

import httpx


@dataclass(frozen=True)
class YouTubeConfig:
    channel_id: str
    access_token: str
    timeout_seconds: int = 20


class YouTubeClient:
    """Cliente HTTP para YouTube Data API v3."""

    BASE_URL = "https://www.googleapis.com/youtube/v3"

    def _request(
        self,
        method: str,
        config: YouTubeConfig,
        path: str,
        *,
        params: dict | None = None,
        json_body: dict | None = None,
    ) -> dict:
        url = f"{self.BASE_URL}/{path.lstrip('/')}"
        headers = {
            "Authorization": f"Bearer {config.access_token}",
            "Content-Type": "application/json",
        }
        with httpx.Client(timeout=config.timeout_seconds) as client:
            response = client.request(
                method,
                url,
                params=params,
                json=json_body,
                headers=headers,
            )
            response.raise_for_status()
            return response.json()

    def get_channel_info(self, config: YouTubeConfig) -> dict:
        return self._request(
            "GET",
            config,
            "channels",
            params={
                "part": "snippet,statistics",
                "id": config.channel_id,
            },
        )

    def list_videos(self, config: YouTubeConfig, max_results: int = 10) -> dict:
        return self._request(
            "GET",
            config,
            "search",
            params={
                "part": "snippet",
                "channelId": config.channel_id,
                "type": "video",
                "order": "date",
                "maxResults": max_results,
            },
        )

    def create_video_upload_session(
        self,
        config: YouTubeConfig,
        title: str,
        description: str,
        privacy_status: str = "private",
        tags: list[str] | None = None,
    ) -> dict:
        body = {
            "snippet": {
                "title": title,
                "description": description,
                "tags": tags or [],
            },
            "status": {
                "privacyStatus": privacy_status,
            },
        }
        return self._request(
            "POST",
            config,
            "videos",
            params={"part": "snippet,status"},
            json_body=body,
        )

    def get_video_statistics(self, config: YouTubeConfig, video_id: str) -> dict:
        return self._request(
            "GET",
            config,
            "videos",
            params={
                "part": "snippet,statistics,status",
                "id": video_id,
            },
        )

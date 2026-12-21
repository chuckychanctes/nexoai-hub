from dataclasses import dataclass

import httpx


@dataclass(frozen=True)
class MetaConfig:
    page_id: str
    access_token: str
    ig_user_id: str = ""
    api_version: str = "v21.0"
    timeout_seconds: int = 15


class MetaGraphClient:
    """Cliente HTTP oficial para Meta Graph API (Facebook Pages e Instagram)."""

    def _request(
        self,
        method: str,
        config: MetaConfig,
        path: str,
        *,
        params: dict | None = None,
        data: dict | None = None,
    ) -> dict:
        url = f"https://graph.facebook.com/{config.api_version}/{path.lstrip('/')}"
        query = {"access_token": config.access_token, **(params or {})}

        with httpx.Client(timeout=config.timeout_seconds) as client:
            response = client.request(method, url, params=query, data=data)
            response.raise_for_status()
            return response.json()

    def publish_facebook_post(
        self,
        config: MetaConfig,
        message: str,
        link: str | None = None,
        image_url: str | None = None,
    ) -> dict:
        if image_url:
            payload: dict = {"url": image_url, "caption": message}
            return self._request(
                "POST",
                config,
                f"{config.page_id}/photos",
                data=payload,
            )

        payload = {"message": message}
        if link:
            payload["link"] = link
        return self._request("POST", config, f"{config.page_id}/feed", data=payload)

    def list_facebook_posts(self, config: MetaConfig, limit: int = 10) -> dict:
        return self._request(
            "GET",
            config,
            f"{config.page_id}/posts",
            params={
                "limit": limit,
                "fields": "id,message,created_time,permalink_url",
            },
        )

    def publish_instagram_media(
        self,
        config: MetaConfig,
        image_url: str,
        caption: str,
    ) -> dict:
        container = self._request(
            "POST",
            config,
            f"{config.ig_user_id}/media",
            data={"image_url": image_url, "caption": caption},
        )
        creation_id = container["id"]
        return self._request(
            "POST",
            config,
            f"{config.ig_user_id}/media_publish",
            data={"creation_id": creation_id},
        )

    def list_instagram_media(self, config: MetaConfig, limit: int = 10) -> dict:
        return self._request(
            "GET",
            config,
            f"{config.ig_user_id}/media",
            params={
                "limit": limit,
                "fields": "id,caption,media_type,media_url,permalink,timestamp",
            },
        )

    def get_insights(
        self,
        config: MetaConfig,
        object_id: str,
        metrics: list[str],
    ) -> dict:
        return self._request(
            "GET",
            config,
            f"{object_id}/insights",
            params={"metric": ",".join(metrics)},
        )

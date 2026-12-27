from __future__ import annotations

from urllib.parse import quote, unquote

from aiohttp import web
from homeassistant.components.http import HomeAssistantView
from homeassistant.components.media_player import BrowseError, MediaClass
from homeassistant.components.media_source import (
    BrowseMediaSource,
    MediaSource,
    MediaSourceItem,
    PlayMedia,
    Unresolvable,
)
from homeassistant.core import HomeAssistant
import re
import secrets

from .const import AUTOMATIC_HYMN_ASSET, DOMAIN

AUDIO_URL = "/api/virtual_carillon_native/audio/{asset}"


def _coordinator(hass: HomeAssistant):
    return next(iter(hass.data.get(DOMAIN, {}).values()), None)


class VirtualCarillonAudioView(HomeAssistantView):
    """Proxy rendered audio through Home Assistant for its media players."""

    url = AUDIO_URL
    name = "api:virtual_carillon_native:audio"
    requires_auth = False

    def __init__(self, hass: HomeAssistant):
        self.hass = hass

    async def get(self, request: web.Request, asset: str) -> web.StreamResponse:
        coordinator = _coordinator(self.hass)
        token = request.query.get("token", "")
        if coordinator is None or not secrets.compare_digest(token, coordinator.token):
            return web.Response(status=403)
        if not re.fullmatch(r"[0-9a-f]{64}", asset):
            return web.Response(status=404)
        path = coordinator.cache / f"{asset}.wav"
        if not await self.hass.async_add_executor_job(path.is_file):
            return web.Response(status=404)
        return web.FileResponse(path, headers={"Content-Type": "audio/wav", "Cache-Control": "private, max-age=300"})


class VirtualCarillonMediaSource(MediaSource):
    """Expose the engine's rendered assets in Home Assistant's media browser."""

    name = "Virtual Carillon Native"

    def __init__(self, hass: HomeAssistant):
        super().__init__(DOMAIN)
        self.hass = hass

    async def async_browse_media(self, item: MediaSourceItem) -> BrowseMediaSource:
        coordinator = _coordinator(self.hass)
        if coordinator is None:
            raise BrowseError("Virtual Carillon Native is not configured")

        identifier = item.identifier or ""
        if not identifier:
            return BrowseMediaSource(
                domain=DOMAIN,
                identifier=None,
                media_class=MediaClass.APP,
                media_content_type="",
                title="Virtual Carillon Native",
                can_play=False,
                can_expand=True,
                children=[
                    self._directory("assets", "All assets"),
                    self._asset_item(self._automatic_asset()),
                    self._directory("assets/bell", "Bells"),
                    self._directory("assets/sequence", "Sequences"),
                    self._directory("hymns", "Hymns"),
                ],
            )

        if identifier == "assets":
            assets = (coordinator.data or {}).get("assets", [])
        elif identifier.startswith("assets/"):
            asset_type = identifier.removeprefix("assets/")
            if asset_type not in {"bell", "sequence"}:
                raise BrowseError(f"Unknown Virtual Carillon Native media path: {identifier}")
            assets = [
                asset
                for asset in (coordinator.data or {}).get("assets", [])
                if isinstance(asset, dict) and asset.get("type") == asset_type
            ]
        elif identifier == "hymns":
            return self._hymn_root((coordinator.data or {}).get("hymns", []))
        elif identifier == "hymns/all":
            assets = (coordinator.data or {}).get("hymns", [])
        elif identifier == "hymns/season":
            seasons = sorted({season for hymn in (coordinator.data or {}).get("hymns", []) for season in self._asset_seasons(hymn)})
            return BrowseMediaSource(
                domain=DOMAIN,
                identifier=identifier,
                media_class=MediaClass.DIRECTORY,
                media_content_type="",
                title="By season",
                can_play=False,
                can_expand=True,
                children_media_class=MediaClass.DIRECTORY,
                children=[
                    self._directory(
                        f"hymns/season/{quote(season, safe='')}",
                        self._season_title(season),
                        children_media_class=MediaClass.MUSIC,
                    )
                    for season in seasons
                ],
            )
        elif identifier.startswith("hymns/season/"):
            season = unquote(identifier.removeprefix("hymns/season/"))
            assets = [
                asset
                for asset in (coordinator.data or {}).get("hymns", [])
                if self._asset_seasons(asset) and season in self._asset_seasons(asset)
            ]
        else:
            raise BrowseError(f"Unknown Virtual Carillon Native media path: {identifier}")

        children = [self._asset_item(asset) for asset in assets if isinstance(asset, dict) and asset.get("id")]
        return BrowseMediaSource(
            domain=DOMAIN,
            identifier=identifier,
            media_class=MediaClass.DIRECTORY,
            media_content_type="",
            title="Hymns" if identifier == "hymns" else "All assets",
            can_play=False,
            can_expand=True,
            children_media_class=MediaClass.MUSIC,
            children=children,
        )

    def _hymn_root(self, hymns: list[dict]) -> BrowseMediaSource:
        children = [self._directory("hymns/all", "All hymns")]
        children.append(self._directory("hymns/season", "By season", children_media_class=MediaClass.DIRECTORY))
        return BrowseMediaSource(
            domain=DOMAIN,
            identifier="hymns",
            media_class=MediaClass.DIRECTORY,
            media_content_type="",
            title="Hymns",
            can_play=False,
            can_expand=True,
            children_media_class=MediaClass.DIRECTORY,
            children=children,
        )

    @staticmethod
    def _asset_seasons(asset: dict) -> set[str]:
        tags = asset.get("liturgicalTags") or {}
        seasons = tags.get("seasons") or asset.get("liturgicalSeasons") or []
        return {str(season).strip().lower().replace(" ", "-") for season in seasons if str(season).strip()}

    @staticmethod
    def _season_title(season: str) -> str:
        return season.replace("-", " ").title()

    async def async_resolve_media(self, item: MediaSourceItem) -> PlayMedia:
        coordinator = _coordinator(self.hass)
        identifier = item.identifier or ""
        if coordinator is None or not identifier.startswith("asset/"):
            raise Unresolvable("Unknown Virtual Carillon Native media item")

        asset_id = unquote(identifier.removeprefix("asset/"))
        if asset_id == AUTOMATIC_HYMN_ASSET:
            asset_id = await self._select_automatic_hymn(coordinator)
        assets = [
            *(coordinator.data or {}).get("assets", []),
            *(coordinator.data or {}).get("hymns", []),
        ]
        if not any(isinstance(asset, dict) and asset.get("id") == asset_id for asset in assets):
            raise Unresolvable(f"Unknown Virtual Carillon Native asset: {asset_id}")

        try:
            from .render import cache_key
            await coordinator.async_prepare(asset_id)
            key = cache_key(asset_id, coordinator.distance_profile, coordinator.verses,
                            coordinator.data["catalog"]["fingerprint"])
        except (ValueError, OSError) as err:
            raise Unresolvable(f"Unable to render Virtual Carillon audio: {err}") from err
        return PlayMedia(f"{AUDIO_URL.format(asset=key)}?token={coordinator.token}", "audio/wav")

    async def _select_automatic_hymn(self, coordinator) -> str:
        """Resolve the virtual item using the selected HA calendar."""
        try:
            asset = await coordinator.async_choose()
        except ValueError as err:
            raise Unresolvable(str(err)) from err
        if not asset:
            raise Unresolvable("No automatic hymn is available today")
        return asset

    @staticmethod
    def _directory(
        identifier: str,
        title: str,
        *,
        children_media_class: MediaClass = MediaClass.MUSIC,
    ) -> BrowseMediaSource:
        return BrowseMediaSource(
            domain=DOMAIN,
            identifier=identifier,
            media_class=MediaClass.DIRECTORY,
            media_content_type="",
            title=title,
            can_play=False,
            can_expand=True,
            children_media_class=MediaClass.MUSIC,
        )

    @staticmethod
    def _asset_item(asset: dict) -> BrowseMediaSource:
        asset_id = str(asset["id"])
        return BrowseMediaSource(
            domain=DOMAIN,
            identifier=f"asset/{quote(asset_id, safe='')}",
            media_class=MediaClass.MUSIC,
            media_content_type="audio/wav",
            title=str(asset.get("name") or asset_id),
            can_play=True,
            can_expand=False,
        )

    @staticmethod
    def _automatic_asset() -> dict:
        return {"id": AUTOMATIC_HYMN_ASSET, "name": "Automatic hymn", "type": "hymn"}


async def async_get_media_source(hass: HomeAssistant) -> VirtualCarillonMediaSource:
    return VirtualCarillonMediaSource(hass)

import logging
from pathlib import Path

import yaml
from pydantic import BaseModel

from . import CONFIG_DIR, utils

logger = logging.getLogger(__name__)

CFG_PATH = CONFIG_DIR / "config.yaml"


class DiscordConfig(BaseModel):
    status_type: str = "artist"
    show_progress: bool = True
    show_source_logo: bool = True
    show_urls: bool = True
    show_ad: bool = True


class SpotifyConfig(BaseModel):
    enabled: bool = False
    client_id: str | None = None
    client_secret: str | None = None
    redirect_uri: str = "http://localhost:8888/callback"


class LastFmConfig(BaseModel):
    enabled: bool = False
    username: str | None = None
    api_key: str | None = None
    # todo: skip if already showing in rpc? tricky though because titles might be slightly different


class PlexConfig(BaseModel):
    enabled: bool = False
    server_url: str | None = None
    token: str | None = None
    libraries: list[str] = []


class SoundCloudConfig(BaseModel):
    enabled: bool = False


class YouTubeConfig(BaseModel):
    enabled: bool = False


class Config(BaseModel):
    discord: DiscordConfig = DiscordConfig()
    spotify: SpotifyConfig = SpotifyConfig()
    lastfm: LastFmConfig = LastFmConfig()
    plex: PlexConfig = PlexConfig()
    soundcloud: SoundCloudConfig = SoundCloudConfig()
    youtube: YouTubeConfig = YouTubeConfig()

    def validate(self):
        # Spotify configuration checks
        if not self.spotify.client_id:
            logger.info(
                "Note: spotify.client_id not configured. Spotify support will be disabled."
            )
        if not self.spotify.client_secret:
            logger.info(
                "Note: spotify.client_secret not configured. Spotify support will be disabled."
            )

        # Last.fm configuration checks
        if not self.lastfm.username:
            logger.info(
                "Note: lastfm.username not configured. Last.fm support will be disabled."
            )
        if not self.lastfm.api_key:
            logger.info(
                "Note: lastfm.api_key not configured. Last.fm support will be disabled."
            )

        # Plex configuration checks
        if not self.plex.server_url:
            logger.info(
                "Note: plex.server_url not configured. Plex support will be disabled."
            )
        if not self.plex.token:
            logger.info(
                "Note: plex.token not configured. Plex support will be disabled."
            )

        # todo return false if nothings enabled? idk
        return True

    def for_source(self, source: str):
        return getattr(
            self,
            source.lower().replace(".", ""),  # todo: hacky and gross but whatever
            None,
        )

    def dump(self):
        return self.model_dump()

    def save(self, path: Path = CFG_PATH):
        with path.open("w") as f:
            yaml.dump(self.dump(), f, Dumper=utils.PrettyDumper, sort_keys=False)

    def migrate(self, path: Path = CFG_PATH):
        raw = _read_raw(path)
        if raw != self.dump():
            try:
                self.save(path)
            except PermissionError:
                logger.info("Config file is read-only, new defaults not persisted.")

    @staticmethod
    def load(path: Path = CFG_PATH):
        return Config(**_read_raw(path))


def _read_raw(path: Path) -> dict:
    try:
        with path.open("r") as f:
            data = yaml.safe_load(f)
    except FileNotFoundError:
        return {}
    if not data:
        return {}
    if not isinstance(data, dict):
        raise ValueError("YAML data is not a dictionary")
    return data


_last_stat: tuple[int, int] | None = None
_cached_config: Config | None = None


def load_config():
    global _last_stat, _cached_config
    try:
        s = CFG_PATH.stat()
    except FileNotFoundError:
        stat = None
    else:
        stat = (s.st_mtime_ns, s.st_size)
    if stat == _last_stat and _cached_config is not None:
        return _cached_config
    _last_stat = stat
    config = Config.load()
    config.migrate()
    _cached_config = config
    return config

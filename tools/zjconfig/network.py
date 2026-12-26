"""HTTPS client loaded only for release lookups and verified downloads."""
from __future__ import annotations

import http.client
import json
import time
import urllib.error
import urllib.parse
import urllib.request

from .common import ConfigError, MAX_DOWNLOAD_BYTES


class HTTPSRedirects(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, request, fp, code, message, headers, newurl):
        if urllib.parse.urlsplit(newurl).scheme != 'https':
            raise ConfigError('Refusing an HTTPS downgrade redirect')
        return super().redirect_request(request, fp, code, message, headers, newurl)


def fetch_bytes(url: str, limit: int = MAX_DOWNLOAD_BYTES, *, timeout=10, budget=45, attempts=2) -> bytes:
    """Fetch HTTPS with size/retry limits and inherited proxy/system CA settings.

    Each attempt gets its own elapsed budget, checked between reads. A blocking
    read is still subject to its socket timeout, so budget is not a hard total
    wall-clock deadline across reads, redirects and retries.
    """
    if urllib.parse.urlsplit(url).scheme != 'https':
        raise ConfigError('Only HTTPS download URLs are supported')
    opener = urllib.request.build_opener(HTTPSRedirects())
    for attempt in range(attempts):
        try:
            request = urllib.request.Request(url, headers={'User-Agent': 'zellij-config/1'})
            deadline = time.monotonic() + budget
            with opener.open(request, timeout=timeout) as response:
                result = bytearray()
                while True:
                    if time.monotonic() > deadline:
                        raise TimeoutError(f'Download exceeded {budget} seconds')
                    block = response.read(min(65536, limit - len(result) + 1))
                    if not block:
                        return bytes(result)
                    result.extend(block)
                    if len(result) > limit:
                        raise ConfigError('Download exceeds the size limit')
        except urllib.error.HTTPError as error:
            if error.code < 500 or attempt + 1 == attempts:
                raise ConfigError(f'HTTP {error.code} fetching {url}') from error
        except (OSError, http.client.HTTPException) as error:
            if attempt + 1 == attempts:
                raise ConfigError(f'Could not download {url}: {error}') from error
        time.sleep(0.25)
    raise ConfigError(f'Could not download {url}')


def github_release(repository: str, tag: str = 'latest') -> dict:
    endpoint = 'latest' if tag == 'latest' else 'tags/' + urllib.parse.quote(tag, safe='')
    release = json.loads(fetch_bytes(f'https://api.github.com/repos/{repository}/releases/{endpoint}', 4 * 1024 * 1024))
    if (not isinstance(release, dict) or not isinstance(release.get('tag_name'), str)
            or not release['tag_name'].strip() or not release['tag_name'].isprintable()):
        raise ConfigError(f'Invalid release tag from {repository}')
    if tag != 'latest' and release['tag_name'] != tag:
        raise ConfigError(f'Release tag from {repository} differs from the requested tag')
    return release

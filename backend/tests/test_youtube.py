import pytest
from app.services.youtube import extract_video_id, YOUTUBE_REGEX


@pytest.mark.parametrize("url,expected", [
    ("https://www.youtube.com/watch?v=dQw4w9WgXcQ", "dQw4w9WgXcQ"),
    ("https://youtu.be/dQw4w9WgXcQ", "dQw4w9WgXcQ"),
    ("https://www.youtube.com/embed/dQw4w9WgXcQ", "dQw4w9WgXcQ"),
    ("https://www.youtube.com/watch?v=4-43lLKaqBQ&t=30s", "4-43lLKaqBQ"),
    ("http://www.youtube.com/watch?v=eVTXPUF4Oz4", "eVTXPUF4Oz4"),
])
def test_extract_video_id_valid(url, expected):
    assert extract_video_id(url) == expected


@pytest.mark.parametrize("url", [
    "https://google.com",
    "https://vimeo.com/12345",
    "not-a-url",
    "",
    "https://www.youtube.com/",
    "https://www.youtube.com/watch?x=123",
])
def test_extract_video_id_invalid(url):
    assert extract_video_id(url) is None


def test_youtube_regex_matches_video_id_only():
    m = YOUTUBE_REGEX.search("https://www.youtube.com/watch?v=abcDEFghijk")
    assert m is not None
    assert m.group(1) == "abcDEFghijk"
    assert len(m.group(1)) == 11


def test_youtube_regex_no_match():
    assert YOUTUBE_REGEX.search("https://www.youtube.com/") is None
    assert YOUTUBE_REGEX.search("https://youtu.be/") is None
    assert YOUTUBE_REGEX.search("") is None

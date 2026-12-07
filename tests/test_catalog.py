from __future__ import annotations
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from catalog import Area, AreaGroup, Keyword, KeywordGroup


def test_area_slugs_unique():
    slugs = [m.slug for m in Area]
    assert len(set(slugs)) == len(slugs)


def test_area_labels_unique():
    labels = [m.label for m in Area]
    assert len(set(labels)) == len(labels)


def test_area_groups_valid():
    for m in Area:
        assert isinstance(m.group, AreaGroup)


def test_area_from_slug_roundtrip():
    for m in Area:
        assert Area.from_slug(m.slug) is m


def test_keyword_slugs_unique():
    slugs = [m.slug for m in Keyword]
    assert len(set(slugs)) == len(slugs)


def test_keyword_labels_unique():
    texts = [m.text for m in Keyword]
    assert len(set(texts)) == len(texts)


def test_keyword_groups_valid():
    for m in Keyword:
        assert isinstance(m.group, KeywordGroup)


def test_keyword_from_slug_roundtrip():
    for m in Keyword:
        assert Keyword.from_slug(m.slug) is m


def test_keyword_defaults_nonempty():
    assert len(Keyword.defaults()) > 0


def test_no_leading_trailing_spaces():
    for m in Keyword:
        assert m.text.strip() == m.text, f"Keyword {m.name!r} text has leading/trailing spaces"
    for m in Area:
        assert m.label.strip() == m.label, f"Area {m.name!r} label has leading/trailing spaces"

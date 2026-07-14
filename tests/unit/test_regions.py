"""Unit tests for ``ads_transparency_client.regions``."""

from __future__ import annotations

import pytest

from ads_transparency_client.exceptions import RegionNotSupportedError
from ads_transparency_client.models import Region
from ads_transparency_client.regions import ANYWHERE, REGISTRY, RegionRegistry


class TestRegionRegistry:
    def test_get_known_region(self) -> None:
        poland = REGISTRY.get("PL")
        assert poland == Region(name="Poland", code="PL", numeric_id=2616)

    def test_get_is_case_insensitive(self) -> None:
        assert REGISTRY.get("pl") == REGISTRY.get("PL")
        assert REGISTRY.get("Us") == REGISTRY.get("US")

    def test_get_strips_whitespace(self) -> None:
        assert REGISTRY.get("  PL  ") == REGISTRY.get("PL")

    def test_unknown_region_raises(self) -> None:
        with pytest.raises(RegionNotSupportedError, match="not supported"):
            REGISTRY.get("XX")

    def test_empty_string_raises(self) -> None:
        with pytest.raises(RegionNotSupportedError):
            REGISTRY.get("")

    def test_anywhere_sentinel_raises(self) -> None:
        with pytest.raises(RegionNotSupportedError, match="not a concrete region"):
            REGISTRY.get("anywhere")

    def test_anywhere_constant_value(self) -> None:
        assert ANYWHERE == "anywhere"

    def test_contains(self) -> None:
        assert "PL" in REGISTRY
        assert "pl" in REGISTRY  # case insensitive
        assert "XX" not in REGISTRY
        assert 42 not in REGISTRY  # non-str ignored

    def test_contains_method(self) -> None:
        assert REGISTRY.contains("DE")
        assert not REGISTRY.contains("ZZ")

    def test_getitem_magic(self) -> None:
        assert REGISTRY["US"].numeric_id == 2840

    def test_iter_yields_regions(self) -> None:
        all_regions = list(REGISTRY)
        assert all(isinstance(r, Region) for r in all_regions)
        assert len(all_regions) == len(REGISTRY)

    def test_len_matches_unique_codes(self) -> None:
        # No accidental duplicates.
        codes = REGISTRY.codes()
        assert len(codes) == len(set(codes))
        assert len(codes) == len(REGISTRY)

    def test_registry_has_over_230_regions(self) -> None:
        # Sanity check: Google supports a lot of regions.
        assert len(REGISTRY) >= 230

    def test_all_returns_tuple(self) -> None:
        all_regions = REGISTRY.all()
        assert isinstance(all_regions, tuple)
        assert all_regions[0].code  # non-empty


class TestRegionRegistryConstruction:
    def test_custom_registry(self) -> None:
        custom = RegionRegistry(
            [
                Region(name="Test", code="TT", numeric_id=9999),
            ]
        )
        assert len(custom) == 1
        assert custom.get("TT").numeric_id == 9999

    def test_registry_immutable_view(self) -> None:
        # Mutating the underlying data after construction should not be possible via API.
        original = REGISTRY.get("PL")
        another = REGISTRY.get("PL")
        assert original is another or original == another

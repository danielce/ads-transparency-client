# Regions

Google's Ads Transparency Center tags every creative with the region(s) where it's shown. The client scopes every search to a region when you pass one.

## ISO 3166-1 alpha-2 codes

```python
from ads_transparency_client import AdsTransparencyClient

with AdsTransparencyClient(region="PL") as client:  # Poland
    ...
```

The code is case-insensitive and whitespace-trimmed, so `"pl"`, `"PL"`, `"  pl  "` are all equivalent.

## Sentinels

`"anywhere"` (the default) disables region filtering entirely. Passing it to the registry directly raises [`RegionNotSupportedError`][ads_transparency_client.RegionNotSupportedError] — it's only valid as a client-level flag.

## Inspecting supported regions

```python
from ads_transparency_client import REGISTRY

print(len(REGISTRY))         # 237 as of this release
print(REGISTRY.get("PL"))    # Region(name='Poland', code='PL', numeric_id=2616)
print("PL" in REGISTRY)      # True
print("XX" in REGISTRY)      # False

for region in REGISTRY:
    print(region.code, region.name)
```

## Custom registry

`RegionRegistry` accepts any `Sequence[Region]`, so you can build a trimmed registry if you only care about a subset of regions:

```python
from ads_transparency_client import Region, RegionRegistry

eu = RegionRegistry([
    Region(name="Poland", code="PL", numeric_id=2616),
    Region(name="Germany", code="DE", numeric_id=2276),
    Region(name="France", code="FR", numeric_id=2250),
])
print(eu.get("DE"))
```

Note that the public client always uses the module-level `REGISTRY` singleton — custom registries are currently only useful for direct lookups, not for client configuration. If you need to plug a custom registry into a client, please open an issue.

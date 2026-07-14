"""Region registry for the Ads Transparency Center API.

Each region is keyed by its ISO 3166-1 alpha-2 code. The registry exposes a
case-insensitive lookup and an immutable view of the full dataset.
"""

from __future__ import annotations

from collections.abc import Iterator, Mapping, Sequence
from types import MappingProxyType
from typing import Final

from .exceptions import RegionNotSupportedError
from .models import Region

#: Sentinel value disabling region filtering.
ANYWHERE: Final[str] = "anywhere"


_REGIONS: Final[tuple[Region, ...]] = (
    Region(name="Albania", code="AL", numeric_id=2008),
    Region(name="Algeria", code="DZ", numeric_id=2012),
    Region(name="American Samoa", code="AS", numeric_id=2016),
    Region(name="Andorra", code="AD", numeric_id=2020),
    Region(name="Angola", code="AO", numeric_id=2024),
    Region(name="Anguilla", code="AI", numeric_id=2660),
    Region(name="Antarctica", code="AQ", numeric_id=2010),
    Region(name="Antigua and Barbuda", code="AG", numeric_id=2028),
    Region(name="Argentina", code="AR", numeric_id=2032),
    Region(name="Armenia", code="AM", numeric_id=2051),
    Region(name="Aruba", code="AW", numeric_id=2533),
    Region(name="Australia", code="AU", numeric_id=2036),
    Region(name="Austria", code="AT", numeric_id=2040),
    Region(name="Azerbaijan", code="AZ", numeric_id=2031),
    Region(name="Bahrain", code="BH", numeric_id=2048),
    Region(name="Bangladesh", code="BD", numeric_id=2050),
    Region(name="Barbados", code="BB", numeric_id=2052),
    Region(name="Belarus", code="BY", numeric_id=2112),
    Region(name="Belgium", code="BE", numeric_id=2056),
    Region(name="Belize", code="BZ", numeric_id=2084),
    Region(name="Benin", code="BJ", numeric_id=2204),
    Region(name="Bermuda", code="BM", numeric_id=2060),
    Region(name="Bhutan", code="BT", numeric_id=2064),
    Region(name="Bolivia", code="BO", numeric_id=2068),
    Region(name="Bosnia and Herzegovina", code="BA", numeric_id=2070),
    Region(name="Botswana", code="BW", numeric_id=2072),
    Region(name="Bouvet Island", code="BV", numeric_id=2074),
    Region(name="Brazil", code="BR", numeric_id=2076),
    Region(name="British Indian Ocean Territory", code="IO", numeric_id=2086),
    Region(name="British Virgin Islands", code="VG", numeric_id=2092),
    Region(name="Brunei", code="BN", numeric_id=2096),
    Region(name="Bulgaria", code="BG", numeric_id=2100),
    Region(name="Burkina Faso", code="BF", numeric_id=2854),
    Region(name="Burundi", code="BI", numeric_id=2108),
    Region(name="Cambodia", code="KH", numeric_id=2116),
    Region(name="Cameroon", code="CM", numeric_id=2120),
    Region(name="Canada", code="CA", numeric_id=2124),
    Region(name="Cape Verde", code="CV", numeric_id=2132),
    Region(name="Caribbean Netherlands", code="BQ", numeric_id=2535),
    Region(name="Cayman Islands", code="KY", numeric_id=2136),
    Region(name="Central African Republic", code="CF", numeric_id=2140),
    Region(name="Chad", code="TD", numeric_id=2148),
    Region(name="Chile", code="CL", numeric_id=2152),
    Region(name="China", code="CN", numeric_id=2156),
    Region(name="Christmas Island", code="CX", numeric_id=2162),
    Region(name="Cocos (Keeling) Islands", code="CC", numeric_id=2166),
    Region(name="Colombia", code="CO", numeric_id=2170),
    Region(name="Comoros", code="KM", numeric_id=2174),
    Region(name="Cook Islands", code="CK", numeric_id=2184),
    Region(name="Costa Rica", code="CR", numeric_id=2188),
    Region(name="Cote d'Ivoire", code="CI", numeric_id=2384),
    Region(name="Croatia", code="HR", numeric_id=2191),
    Region(name="Curacao", code="CW", numeric_id=2531),
    Region(name="Cyprus", code="CY", numeric_id=2194),
    Region(name="Czechia", code="CZ", numeric_id=2203),
    Region(name="Democratic Republic of the Congo", code="CD", numeric_id=2180),
    Region(name="Denmark", code="DK", numeric_id=2208),
    Region(name="Djibouti", code="DJ", numeric_id=2262),
    Region(name="Dominica", code="DM", numeric_id=2212),
    Region(name="Dominican Republic", code="DO", numeric_id=2214),
    Region(name="Ecuador", code="EC", numeric_id=2218),
    Region(name="Egypt", code="EG", numeric_id=2818),
    Region(name="El Salvador", code="SV", numeric_id=2222),
    Region(name="Equatorial Guinea", code="GQ", numeric_id=2226),
    Region(name="Eritrea", code="ER", numeric_id=2232),
    Region(name="Estonia", code="EE", numeric_id=2233),
    Region(name="Eswatini", code="SZ", numeric_id=2748),
    Region(name="Ethiopia", code="ET", numeric_id=2231),
    Region(name="Falkland Islands (Islas Malvinas)", code="FK", numeric_id=2238),
    Region(name="Faroe Islands", code="FO", numeric_id=2234),
    Region(name="Fiji", code="FJ", numeric_id=2242),
    Region(name="Finland", code="FI", numeric_id=2246),
    Region(name="France", code="FR", numeric_id=2250),
    Region(name="French Guiana", code="GF", numeric_id=2254),
    Region(name="French Polynesia", code="PF", numeric_id=2258),
    Region(name="French Southern and Antarctic Lands", code="TF", numeric_id=2260),
    Region(name="Gabon", code="GA", numeric_id=2266),
    Region(name="Georgia", code="GE", numeric_id=2268),
    Region(name="Germany", code="DE", numeric_id=2276),
    Region(name="Ghana", code="GH", numeric_id=2288),
    Region(name="Gibraltar", code="GI", numeric_id=2292),
    Region(name="Greece", code="GR", numeric_id=2300),
    Region(name="Greenland", code="GL", numeric_id=2304),
    Region(name="Grenada", code="GD", numeric_id=2308),
    Region(name="Guadeloupe", code="GP", numeric_id=2312),
    Region(name="Guam", code="GU", numeric_id=2316),
    Region(name="Guatemala", code="GT", numeric_id=2320),
    Region(name="Guernsey", code="GG", numeric_id=2831),
    Region(name="Guinea", code="GN", numeric_id=2324),
    Region(name="Guinea-Bissau", code="GW", numeric_id=2624),
    Region(name="Guyana", code="GY", numeric_id=2328),
    Region(name="Haiti", code="HT", numeric_id=2332),
    Region(name="Heard Island and McDonald Islands", code="HM", numeric_id=2334),
    Region(name="Honduras", code="HN", numeric_id=2340),
    Region(name="Hong Kong", code="HK", numeric_id=2344),
    Region(name="Hungary", code="HU", numeric_id=2348),
    Region(name="Iceland", code="IS", numeric_id=2352),
    Region(name="India", code="IN", numeric_id=2356),
    Region(name="Indonesia", code="ID", numeric_id=2360),
    Region(name="Iraq", code="IQ", numeric_id=2368),
    Region(name="Ireland", code="IE", numeric_id=2372),
    Region(name="Isle of Man", code="IM", numeric_id=20340),
    Region(name="Israel", code="IL", numeric_id=2376),
    Region(name="Italy", code="IT", numeric_id=2380),
    Region(name="Jamaica", code="JM", numeric_id=2388),
    Region(name="Japan", code="JP", numeric_id=2392),
    Region(name="Jersey", code="JE", numeric_id=2832),
    Region(name="Jordan", code="JO", numeric_id=2400),
    Region(name="Kazakhstan", code="KZ", numeric_id=2398),
    Region(name="Kenya", code="KE", numeric_id=2404),
    Region(name="Kiribati", code="KI", numeric_id=2296),
    Region(name="Kuwait", code="KW", numeric_id=2414),
    Region(name="Kyrgyzstan", code="KG", numeric_id=2417),
    Region(name="Laos", code="LA", numeric_id=2418),
    Region(name="Latvia", code="LV", numeric_id=2428),
    Region(name="Lebanon", code="LB", numeric_id=2422),
    Region(name="Lesotho", code="LS", numeric_id=2426),
    Region(name="Liberia", code="LR", numeric_id=2430),
    Region(name="Libya", code="LY", numeric_id=2434),
    Region(name="Liechtenstein", code="LI", numeric_id=2438),
    Region(name="Lithuania", code="LT", numeric_id=2440),
    Region(name="Luxembourg", code="LU", numeric_id=2442),
    Region(name="Macao", code="MO", numeric_id=2446),
    Region(name="Madagascar", code="MG", numeric_id=2450),
    Region(name="Malawi", code="MW", numeric_id=2454),
    Region(name="Malaysia", code="MY", numeric_id=2458),
    Region(name="Maldives", code="MV", numeric_id=2462),
    Region(name="Mali", code="ML", numeric_id=2466),
    Region(name="Malta", code="MT", numeric_id=2470),
    Region(name="Marshall Islands", code="MH", numeric_id=2584),
    Region(name="Martinique", code="MQ", numeric_id=2474),
    Region(name="Mauritania", code="MR", numeric_id=2478),
    Region(name="Mauritius", code="MU", numeric_id=2480),
    Region(name="Mayotte", code="YT", numeric_id=2175),
    Region(name="Mexico", code="MX", numeric_id=2484),
    Region(name="Micronesia", code="FM", numeric_id=2583),
    Region(name="Moldova", code="MD", numeric_id=2498),
    Region(name="Monaco", code="MC", numeric_id=2492),
    Region(name="Mongolia", code="MN", numeric_id=2496),
    Region(name="Montenegro", code="ME", numeric_id=2499),
    Region(name="Montserrat", code="MS", numeric_id=2500),
    Region(name="Morocco", code="MA", numeric_id=2504),
    Region(name="Mozambique", code="MZ", numeric_id=2508),
    Region(name="Myanmar (Burma)", code="MM", numeric_id=2104),
    Region(name="Namibia", code="NA", numeric_id=2516),
    Region(name="Nauru", code="NR", numeric_id=2520),
    Region(name="Nepal", code="NP", numeric_id=2524),
    Region(name="Netherlands", code="NL", numeric_id=2528),
    Region(name="New Caledonia", code="NC", numeric_id=2540),
    Region(name="New Zealand", code="NZ", numeric_id=2554),
    Region(name="Nicaragua", code="NI", numeric_id=2558),
    Region(name="Niger", code="NE", numeric_id=2562),
    Region(name="Nigeria", code="NG", numeric_id=2566),
    Region(name="Niue", code="NU", numeric_id=2570),
    Region(name="Norfolk Island", code="NF", numeric_id=2574),
    Region(name="North Macedonia", code="MK", numeric_id=2807),
    Region(name="Northern Mariana Islands", code="MP", numeric_id=2580),
    Region(name="Norway", code="NO", numeric_id=2578),
    Region(name="Oman", code="OM", numeric_id=2512),
    Region(name="Pakistan", code="PK", numeric_id=2586),
    Region(name="Palau", code="PW", numeric_id=2585),
    Region(name="Palestine", code="PS", numeric_id=2275),
    Region(name="Panama", code="PA", numeric_id=2591),
    Region(name="Papua New Guinea", code="PG", numeric_id=2598),
    Region(name="Paraguay", code="PY", numeric_id=2600),
    Region(name="Peru", code="PE", numeric_id=2604),
    Region(name="Philippines", code="PH", numeric_id=2608),
    Region(name="Pitcairn Islands", code="PN", numeric_id=2612),
    Region(name="Poland", code="PL", numeric_id=2616),
    Region(name="Portugal", code="PT", numeric_id=2620),
    Region(name="Puerto Rico", code="PR", numeric_id=2630),
    Region(name="Qatar", code="QA", numeric_id=2634),
    Region(name="Republic of the Congo", code="CG", numeric_id=2178),
    Region(name="Reunion", code="RE", numeric_id=2638),
    Region(name="Romania", code="RO", numeric_id=2642),
    Region(name="Rwanda", code="RW", numeric_id=2646),
    Region(name="Saint Helena, Ascension and Tristan da Cunha", code="SH", numeric_id=2654),
    Region(name="Saint Kitts and Nevis", code="KN", numeric_id=2659),
    Region(name="Saint Lucia", code="LC", numeric_id=2662),
    Region(name="Saint Pierre and Miquelon", code="PM", numeric_id=2666),
    Region(name="Saint Vincent and the Grenadines", code="VC", numeric_id=2670),
    Region(name="Samoa", code="WS", numeric_id=2882),
    Region(name="San Marino", code="SM", numeric_id=2674),
    Region(name="Sao Tome and Principe", code="ST", numeric_id=2678),
    Region(name="Saudi Arabia", code="SA", numeric_id=2682),
    Region(name="Senegal", code="SN", numeric_id=2686),
    Region(name="Seychelles", code="SC", numeric_id=2690),
    Region(name="Sierra Leone", code="SL", numeric_id=2694),
    Region(name="Singapore", code="SG", numeric_id=2702),
    Region(name="Sint Maarten", code="SX", numeric_id=2534),
    Region(name="Slovakia", code="SK", numeric_id=2703),
    Region(name="Slovenia", code="SI", numeric_id=2705),
    Region(name="Solomon Islands", code="SB", numeric_id=2090),
    Region(name="Somalia", code="SO", numeric_id=2706),
    Region(name="South Africa", code="ZA", numeric_id=2710),
    Region(name="South Georgia and the South Sandwich Islands", code="GS", numeric_id=2239),
    Region(name="South Korea", code="KR", numeric_id=2410),
    Region(name="Spain", code="ES", numeric_id=2724),
    Region(name="Sri Lanka", code="LK", numeric_id=2144),
    Region(name="Suriname", code="SR", numeric_id=2740),
    Region(name="Svalbard and Jan Mayen", code="SJ", numeric_id=2744),
    Region(name="Switzerland", code="CH", numeric_id=2756),
    Region(name="Sweden", code="SE", numeric_id=2752),
    Region(name="Taiwan", code="TW", numeric_id=2158),
    Region(name="Tajikistan", code="TJ", numeric_id=2762),
    Region(name="Tanzania", code="TZ", numeric_id=2834),
    Region(name="Thailand", code="TH", numeric_id=2764),
    Region(name="The Bahamas", code="BS", numeric_id=2044),
    Region(name="The Gambia", code="GM", numeric_id=2270),
    Region(name="Timor-Leste", code="TL", numeric_id=2626),
    Region(name="Togo", code="TG", numeric_id=2768),
    Region(name="Tokelau", code="TK", numeric_id=2772),
    Region(name="Tonga", code="TO", numeric_id=2776),
    Region(name="Trinidad and Tobago", code="TT", numeric_id=2780),
    Region(name="Tunisia", code="TN", numeric_id=2788),
    Region(name="Turkiye", code="TR", numeric_id=2792),
    Region(name="Turkmenistan", code="TM", numeric_id=2795),
    Region(name="Turks and Caicos Islands", code="TC", numeric_id=2796),
    Region(name="Tuvalu", code="TV", numeric_id=2798),
    Region(name="U.S. Virgin Islands", code="VI", numeric_id=2850),
    Region(name="Uganda", code="UG", numeric_id=2800),
    Region(name="Ukraine", code="UA", numeric_id=2804),
    Region(name="United Arab Emirates", code="AE", numeric_id=2784),
    Region(name="United Kingdom", code="GB", numeric_id=2826),
    Region(name="United States", code="US", numeric_id=2840),
    Region(name="United States Minor Outlying Islands", code="UM", numeric_id=2581),
    Region(name="Uruguay", code="UY", numeric_id=2858),
    Region(name="Uzbekistan", code="UZ", numeric_id=2860),
    Region(name="Vanuatu", code="VU", numeric_id=2548),
    Region(name="Vatican City", code="VA", numeric_id=2336),
    Region(name="Venezuela", code="VE", numeric_id=2862),
    Region(name="Vietnam", code="VN", numeric_id=2704),
    Region(name="Wallis and Futuna", code="WF", numeric_id=2876),
    Region(name="Western Sahara", code="EH", numeric_id=2732),
    Region(name="Yemen", code="YE", numeric_id=2887),
    Region(name="Zambia", code="ZM", numeric_id=2894),
    Region(name="Zimbabwe", code="ZW", numeric_id=2716),
)


class RegionRegistry:
    """Immutable, case-insensitive lookup table over :data:`_REGIONS`."""

    __slots__ = ("_data",)

    def __init__(self, regions: Sequence[Region]) -> None:
        self._data: Mapping[str, Region] = MappingProxyType({r.code.upper(): r for r in regions})

    def get(self, code: str) -> Region:
        """Return the :class:`Region` for ``code`` or raise.

        ``code`` is case-insensitive. The sentinel ``"anywhere"`` raises
        :class:`~ads_transparency_client.exceptions.RegionNotSupportedError`
        because the registry only stores real regions.
        """
        normalized = code.strip().upper()
        if normalized == ANYWHERE.upper():
            err = "'anywhere' is not a concrete region; pass it directly to the client."
            raise RegionNotSupportedError(err)
        try:
            return self._data[normalized]
        except KeyError as exc:
            err = f"Region {code!r} is not supported."
            raise RegionNotSupportedError(err) from exc

    def contains(self, code: str) -> bool:
        """``True`` if ``code`` (case-insensitive) maps to a known region."""
        return code.strip().upper() in self._data

    def all(self) -> tuple[Region, ...]:
        """All known regions as a tuple (insertion order)."""
        return tuple(self._data.values())

    def codes(self) -> tuple[str, ...]:
        """All known region codes, upper-cased."""
        return tuple(self._data.keys())

    def __iter__(self) -> Iterator[Region]:
        return iter(self._data.values())

    def __len__(self) -> int:
        return len(self._data)

    def __contains__(self, code: object) -> bool:
        return isinstance(code, str) and self.contains(code)

    def __getitem__(self, code: str) -> Region:
        return self.get(code)


REGISTRY: Final[RegionRegistry] = RegionRegistry(_REGIONS)
"""Module-level singleton instance. Reuse this rather than constructing new ones."""


def get_region(code: str) -> Region:
    """Shortcut for :py:meth:`REGISTRY.get`."""
    return REGISTRY.get(code)


__all__ = [
    "ANYWHERE",
    "REGISTRY",
    "RegionRegistry",
    "get_region",
]

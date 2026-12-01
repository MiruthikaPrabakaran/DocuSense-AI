"""Machine learning preprocessing, validation, training, and inference package."""

CATEGORIES: tuple[str, ...] = (
    "Identity & KYC",
    "Banking & Finance",
    "Land & Legal / Property",
    "Personal Documents",
    "Spam / Junk",
)

CATEGORY_TO_ID: dict[str, int] = {name: idx for idx, name in enumerate(CATEGORIES)}
ID_TO_CATEGORY: dict[int, str] = {idx: name for idx, name in enumerate(CATEGORIES)}

"""Generate a large, realistic demo catalog with multi-image galleries.

    python manage.py generate_catalog            # grow the catalog to 500 products
    python manage.py generate_catalog --total 300

Safe to re-run: existing products are kept, and extra gallery images are only
added to products that do not have any yet.
"""
import random
from decimal import Decimal

from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand
from django.utils.text import slugify

from store.models import Category, Product, ProductImage

from ._catalog_art import COLORS, DRAWERS, render
from ._catalog_specs import build_specs

PHONE_COLORS = ["Midnight Black", "Ocean Blue", "Titanium Grey", "Sunset Orange", "Lavender", "Forest Green", "Starlight White", "Coral Red"]
LAPTOP_COLORS = ["Silver", "Graphite", "Midnight Black", "Starlight White", "Navy Blue"]
ANY_COLORS = list(COLORS)

# category slug -> list of (type, brand, [(line, base price)], variants, colors)
STORAGE = [("128GB", 1.0), ("256GB", 1.12), ("512GB", 1.3)]
CONFIGS = [("8GB/256GB", 1.0), ("8GB/512GB", 1.1), ("16GB/512GB", 1.25), ("16GB/1TB", 1.42), ("32GB/1TB", 1.7)]
NONE = [("", 1.0)]

CATALOG = {
    "mobiles": [
        ("phone", "Apple", [("iPhone 15", 79900), ("iPhone 15 Plus", 89900), ("iPhone 15 Pro", 134900), ("iPhone 14", 69900), ("iPhone 13", 52900), ("iPhone SE", 49900)], STORAGE, PHONE_COLORS),
        ("phone", "Samsung", [("Galaxy S24", 74999), ("Galaxy S24 Ultra", 129999), ("Galaxy S23 FE", 49999), ("Galaxy A55", 39999), ("Galaxy A35", 30999), ("Galaxy M34", 16999), ("Galaxy Z Flip5", 99999)], STORAGE, PHONE_COLORS),
        ("phone", "OnePlus", [("12", 64999), ("12R", 39999), ("Nord CE4", 24999), ("Nord 3", 33999)], STORAGE, PHONE_COLORS),
        ("phone", "Google", [("Pixel 8", 75999), ("Pixel 8 Pro", 106999), ("Pixel 7a", 43999)], STORAGE, PHONE_COLORS),
        ("phone", "Xiaomi", [("14", 69999), ("13T Pro", 49999), ("Redmi Note 13 Pro", 25999), ("Redmi 13C", 9999), ("Poco X6 Pro", 26999), ("Poco F6", 29999)], STORAGE, PHONE_COLORS),
        ("phone", "Realme", [("GT 6T", 30999), ("12 Pro+", 29999), ("Narzo 70 Pro", 18999), ("C67", 12999)], STORAGE, PHONE_COLORS),
        ("phone", "Vivo", [("V30", 33999), ("V29e", 25999), ("T3 Pro", 24999), ("X100", 63999), ("Y200", 21999)], STORAGE, PHONE_COLORS),
        ("phone", "Oppo", [("Reno 11 Pro", 39999), ("Reno 11", 29999), ("F25 Pro", 23999), ("A79", 17999)], STORAGE, PHONE_COLORS),
        ("phone", "Motorola", [("Edge 50 Pro", 31999), ("Edge 40 Neo", 22999), ("G84", 17999), ("G54", 13999), ("Razr 40", 59999)], STORAGE, PHONE_COLORS),
        ("phone", "Nothing", [("Phone (2)", 44999), ("Phone (2a)", 23999), ("CMF Phone 1", 15999)], STORAGE, PHONE_COLORS),
        ("phone", "iQOO", [("12", 52999), ("Neo 9 Pro", 35999), ("Z9", 19999)], STORAGE, PHONE_COLORS),
        ("phone", "Honor", [("90", 37999), ("X9b", 25999)], STORAGE, PHONE_COLORS),
        ("phone", "Infinix", [("Zero 30", 23999), ("Note 40 Pro", 18999), ("Hot 40", 10999)], STORAGE, PHONE_COLORS),
    ],
    "laptops": [
        ("laptop", "Apple", [("MacBook Air 13 M2", 99900), ("MacBook Air 15 M3", 134900), ("MacBook Pro 14 M3", 169900), ("MacBook Pro 16 M3 Pro", 249900)], CONFIGS, LAPTOP_COLORS),
        ("laptop", "Dell", [("XPS 13", 109990), ("XPS 15", 169990), ("Inspiron 15", 52990), ("Inspiron 14 2-in-1", 64990), ("Latitude 7440", 119990), ("G15 Gaming", 89990)], CONFIGS, LAPTOP_COLORS),
        ("laptop", "HP", [("Pavilion 15", 56990), ("Envy x360", 84990), ("Spectre x360 14", 139990), ("Victus 16", 79990), ("Omen 16", 124990), ("15s", 44990)], CONFIGS, LAPTOP_COLORS),
        ("laptop", "Lenovo", [("ThinkPad E14", 59990), ("ThinkPad X1 Carbon", 159990), ("IdeaPad Slim 3", 39990), ("IdeaPad Flex 5", 62990), ("Legion 5i", 99990), ("Yoga Slim 7", 89990), ("LOQ 15", 74990)], CONFIGS, LAPTOP_COLORS),
        ("laptop", "ASUS", [("Zenbook 14 OLED", 84990), ("Vivobook 15", 41990), ("Vivobook S 14", 69990), ("TUF Gaming A15", 69990), ("ROG Strix G16", 129990), ("ROG Zephyrus G14", 159990)], CONFIGS, LAPTOP_COLORS),
        ("laptop", "Acer", [("Aspire 5", 42990), ("Swift Go 14", 69990), ("Nitro V 15", 72990), ("Predator Helios Neo", 109990), ("Extensa 15", 32990)], CONFIGS, LAPTOP_COLORS),
        ("laptop", "MSI", [("Modern 14", 46990), ("Katana 15", 99990), ("Thin GF63", 62990), ("Prestige 14", 89990)], CONFIGS, LAPTOP_COLORS),
        ("laptop", "Microsoft", [("Surface Laptop 5", 119990), ("Surface Laptop Go 3", 69990)], CONFIGS, LAPTOP_COLORS),
        ("laptop", "Samsung", [("Galaxy Book3", 62990), ("Galaxy Book3 Pro", 119990)], CONFIGS, LAPTOP_COLORS),
    ],
    "accessories": [
        ("headphones", "Sony", [("WH-1000XM5", 29990), ("WH-CH720N", 9990), ("WH-XB910N", 19990)], NONE, ANY_COLORS),
        ("headphones", "Bose", [("QuietComfort 45", 29900), ("QuietComfort Ultra", 35900), ("700", 32900)], NONE, ANY_COLORS),
        ("headphones", "JBL", [("Tune 770NC", 7999), ("Live 660NC", 9999), ("Tune 510BT", 3499), ("Club One", 17999)], NONE, ANY_COLORS),
        ("headphones", "Sennheiser", [("Momentum 4", 29990), ("HD 450BT", 9990), ("Accentum", 14990)], NONE, ANY_COLORS),
        ("headphones", "boAt", [("Rockerz 450", 1499), ("Rockerz 550", 1999), ("Nirvana Ion ANC", 3499)], NONE, ANY_COLORS),
        ("earbuds", "Apple", [("AirPods 3rd Gen", 18900), ("AirPods Pro 2", 24900)], NONE, ["Starlight White"]),
        ("earbuds", "Samsung", [("Galaxy Buds2 Pro", 14999), ("Galaxy Buds FE", 7999), ("Galaxy Buds3", 17999)], NONE, ANY_COLORS),
        ("earbuds", "OnePlus", [("Buds 3", 5499), ("Nord Buds 2r", 2199), ("Buds Pro 2", 11999)], NONE, ANY_COLORS),
        ("earbuds", "Nothing", [("Ear (2)", 9999), ("Ear (a)", 7999), ("CMF Buds Pro", 3499)], NONE, ANY_COLORS),
        ("earbuds", "boAt", [("Airdopes 141", 1299), ("Airdopes 311 Pro", 1799), ("Airdopes Alpha", 1499)], NONE, ANY_COLORS),
        ("earbuds", "Jabra", [("Elite 4", 9999), ("Elite 8 Active", 17999)], NONE, ANY_COLORS),
        ("charger", "Anker", [("Nano 20W", 1499), ("Nano II 45W", 2999), ("Prime 65W GaN", 4499), ("Prime 100W GaN", 6499), ("735 GaNPrime 65W", 4299)], NONE, ["Midnight Black", "Starlight White", "Graphite"]),
        ("charger", "Belkin", [("BoostCharge 25W", 1999), ("BoostCharge Pro 65W", 5499), ("Dual USB-C 40W", 3299)], NONE, ["Midnight Black", "Starlight White"]),
        ("charger", "Baseus", [("GaN5 Pro 65W", 3999), ("GaN3 Pro 100W", 5999), ("Super Si 30W", 1799)], NONE, ["Midnight Black", "Starlight White", "Navy Blue"]),
        ("charger", "Ambrane", [("RAAP 33W", 899), ("Stylo Q 20W", 599)], NONE, ["Midnight Black", "Starlight White"]),
        ("powerbank", "Anker", [("PowerCore 10000", 2499), ("PowerCore 20000", 3999), ("737 PowerCore 24K", 11999), ("Nano 5000 MagGo", 4499)], NONE, ["Midnight Black", "Ocean Blue", "Starlight White", "Forest Green"]),
        ("powerbank", "Mi", [("Power Bank 3i 20000", 2299), ("Pocket Pro 10000", 1999)], NONE, ["Midnight Black", "Silver"]),
        ("powerbank", "Realme", [("Fast Charge 10000", 1799), ("Fast Charge 20000", 2899)], NONE, ["Midnight Black", "Sunset Orange"]),
        ("powerbank", "Portronics", [("Power Brick 20000", 2499), ("Luxcell 10K", 1399)], NONE, ["Midnight Black", "Navy Blue", "Silver"]),
        ("watch", "Apple", [("Watch Series 9", 41900), ("Watch SE", 29900), ("Watch Ultra 2", 89900)], NONE, ["Midnight Black", "Starlight White", "Silver", "Coral Red"]),
        ("watch", "Samsung", [("Galaxy Watch6", 29999), ("Galaxy Watch6 Classic", 36999), ("Galaxy Fit3", 4999)], NONE, ANY_COLORS),
        ("watch", "Noise", [("ColorFit Pro 5", 3999), ("ColorFit Ultra 3", 4499), ("Pulse 2 Max", 1999)], NONE, ANY_COLORS),
        ("watch", "Fire-Boltt", [("Ninja Call Pro", 1499), ("Phoenix Ultra", 2499), ("Gladiator", 3499)], NONE, ANY_COLORS),
        ("watch", "Amazfit", [("GTR 4", 14999), ("Bip 5", 4999), ("Active 2", 9999)], NONE, ANY_COLORS),
        ("watch", "Garmin", [("Forerunner 265", 39990), ("Venu 3", 47990), ("Vivoactive 5", 28990)], NONE, ANY_COLORS),
    ],
    "cameras": [
        ("camera", "Canon", [("EOS R50", 72995), ("EOS R10", 89995), ("EOS R7", 149995), ("EOS R6 Mark II", 239995), ("EOS 1500D", 38995), ("PowerShot G7 X III", 74995)], NONE, ["Midnight Black", "Silver"]),
        ("camera", "Nikon", [("Z30", 59995), ("Z50", 77995), ("Z5", 129995), ("Z6 II", 175995), ("D3500", 42995), ("COOLPIX P1000", 99995)], NONE, ["Midnight Black", "Silver"]),
        ("camera", "Sony", [("Alpha ZV-E10", 59990), ("Alpha 6400", 79990), ("Alpha 7 IV", 242990), ("Alpha 7C II", 219990), ("ZV-1 II", 69990), ("RX100 VII", 99990)], NONE, ["Midnight Black", "Silver", "Starlight White"]),
        ("camera", "Fujifilm", [("X-T30 II", 79999), ("X-S20", 119999), ("X-H2", 189999), ("X100VI", 164999), ("Instax Mini 12", 7999), ("Instax Wide 400", 11999)], NONE, ["Midnight Black", "Silver", "Sand Gold", "Lavender"]),
        ("camera", "Panasonic", [("Lumix S5 II", 177990), ("Lumix G85", 59990), ("Lumix ZS99", 39990)], NONE, ["Midnight Black", "Silver"]),
        ("camera", "GoPro", [("Hero 12 Black", 39990), ("Hero 11", 32990), ("Hero 10", 29990), ("Max 360", 42990)], NONE, ["Midnight Black", "Graphite"]),
        ("camera", "Insta360", [("X3", 39900), ("Ace Pro", 42900), ("GO 3", 28900)], NONE, ["Midnight Black", "Graphite", "Starlight White"]),
        ("drone", "DJI", [("Mini 3", 49990), ("Mini 4 Pro", 79990), ("Air 3", 119990), ("Avata 2", 89990), ("Neo", 19990)], NONE, ["Graphite", "Starlight White"]),
    ],
    "gaming": [
        ("console", "Sony", [("PlayStation 5 Slim", 49990), ("PlayStation 5 Digital", 44990), ("PlayStation 5 Pro", 74990)], NONE, ["Starlight White", "Midnight Black"]),
        ("console", "Microsoft", [("Xbox Series X", 49990), ("Xbox Series S", 34990)], NONE, ["Midnight Black", "Starlight White"]),
        ("controller", "Sony", [("DualSense", 5990), ("DualSense Edge", 17990)], NONE, ANY_COLORS),
        ("controller", "Microsoft", [("Xbox Wireless Controller", 5490), ("Xbox Elite Series 2", 15990)], NONE, ANY_COLORS),
        ("controller", "8BitDo", [("Ultimate Bluetooth", 4999), ("Pro 2", 4999), ("SN30 Pro", 3999)], NONE, ANY_COLORS),
        ("controller", "Razer", [("Wolverine V2", 9999), ("Kishi Ultra", 14999)], NONE, ANY_COLORS),
        ("mouse", "Logitech", [("G502 X", 7495), ("G304 Lightspeed", 3995), ("G Pro X Superlight 2", 13495), ("G102", 1495), ("MX Master 3S", 9995)], NONE, ["Midnight Black", "Starlight White", "Graphite"]),
        ("mouse", "Razer", [("DeathAdder V3", 5990), ("Viper V3 Pro", 14990), ("Basilisk V3", 6990), ("Orochi V2", 5490)], NONE, ["Midnight Black", "Starlight White"]),
        ("mouse", "SteelSeries", [("Rival 3", 2499), ("Aerox 5", 7999), ("Prime Wireless", 8999)], NONE, ["Midnight Black", "Starlight White"]),
        ("mouse", "HyperX", [("Pulsefire Haste 2", 5999), ("Pulsefire Core", 1999)], NONE, ["Midnight Black", "Starlight White", "Coral Red"]),
        ("keyboard", "Keychron", [("K2 V2", 8999), ("K8 Pro", 10999), ("Q1 Pro", 17999), ("K6", 7499)], NONE, ["Graphite", "Silver", "Navy Blue", "Sand Gold"]),
        ("keyboard", "Logitech", [("G413 SE", 4995), ("G Pro X", 11495), ("MX Keys S", 10995), ("K380", 2995)], NONE, ["Midnight Black", "Graphite", "Starlight White", "Lavender"]),
        ("keyboard", "Redragon", [("K552 Kumara", 2499), ("K617 Fizz", 2799), ("K629 Shyiva", 3999)], NONE, ["Midnight Black", "Starlight White", "Coral Red"]),
        ("keyboard", "Corsair", [("K70 RGB Pro", 14999), ("K65 Mini", 9999), ("K100 Air", 24999)], NONE, ["Midnight Black", "Silver"]),
        ("headphones", "HyperX", [("Cloud II", 7999), ("Cloud Alpha", 8999), ("Cloud Stinger 2", 3999)], NONE, ["Midnight Black", "Coral Red", "Navy Blue"]),
        ("headphones", "Razer", [("Kraken V3", 8999), ("BlackShark V2 Pro", 17999), ("Barracuda X", 9999)], NONE, ["Midnight Black", "Starlight White", "Forest Green"]),
        ("headphones", "SteelSeries", [("Arctis Nova 1", 6999), ("Arctis Nova 7", 18999), ("Arctis 9X", 17999)], NONE, ["Midnight Black", "Starlight White"]),
        ("headphones", "Logitech", [("G Pro X 2", 19995), ("G435", 5995), ("G335", 4995)], NONE, ["Midnight Black", "Starlight White", "Lavender"]),
    ],
    "smart-home": [
        ("speaker", "Amazon", [("Echo Dot 5th Gen", 5499), ("Echo Dot with Clock", 6499), ("Echo 4th Gen", 9999), ("Echo Pop", 3999), ("Echo Studio", 19999)], NONE, ["Midnight Black", "Navy Blue", "Starlight White", "Lavender"]),
        ("speaker", "Google", [("Nest Mini", 3499), ("Nest Audio", 7999), ("Nest Hub 2nd Gen", 9999)], NONE, ["Graphite", "Starlight White", "Coral Red", "Sand Gold"]),
        ("speaker", "Apple", [("HomePod mini", 10900), ("HomePod 2nd Gen", 32900)], NONE, ["Midnight Black", "Starlight White", "Sunset Orange", "Ocean Blue"]),
        ("speaker", "Sonos", [("One SL", 17999), ("Era 100", 24999), ("Roam 2", 15999)], NONE, ["Midnight Black", "Starlight White"]),
        ("bulb", "Philips", [("Hue White & Color E27", 3499), ("Hue White Ambiance", 2299), ("Wiz Smart 9W", 899), ("Wiz Color 12W", 1199)], NONE, ["Ocean Blue", "Sunset Orange", "Lavender", "Starlight White", "Forest Green"]),
        ("bulb", "Wipro", [("Smart Bulb 9W", 749), ("Garnet 12W Color", 999)], NONE, ["Starlight White", "Ocean Blue", "Coral Red"]),
        ("bulb", "Syska", [("Smart LED 9W", 699), ("Smart RGB 12W", 999)], NONE, ["Starlight White", "Lavender", "Sunset Orange"]),
        ("bulb", "TP-Link", [("Tapo L530E", 899), ("Tapo L535E", 1299), ("Kasa KL130", 1499)], NONE, ["Starlight White", "Ocean Blue", "Coral Red", "Forest Green"]),
        ("plug", "TP-Link", [("Tapo P100", 799), ("Tapo P110 Energy", 1299), ("Kasa HS103", 999)], NONE, ["Starlight White", "Graphite"]),
        ("plug", "Wipro", [("16A Smart Plug", 1099), ("10A Smart Plug", 899)], NONE, ["Starlight White", "Graphite"]),
        ("plug", "Mi", [("Smart Plug WiFi", 1299), ("Smart Plug Zigbee", 1499)], NONE, ["Starlight White", "Silver"]),
        ("securitycam", "Ring", [("Indoor Cam 2nd Gen", 4999), ("Stick Up Cam", 7999)], NONE, ["Starlight White", "Midnight Black"]),
        ("securitycam", "TP-Link", [("Tapo C200", 1699), ("Tapo C310", 3499), ("Tapo C520WS", 5499), ("Tapo C100", 1299)], NONE, ["Starlight White", "Graphite"]),
        ("securitycam", "Mi", [("360 Home Security 2K", 3299), ("Wireless Outdoor Cam", 4999)], NONE, ["Starlight White", "Silver"]),
        ("securitycam", "Imou", [("Ranger 2", 2699), ("Cruiser SE+", 5999), ("Bullet 2C", 3499)], NONE, ["Starlight White", "Graphite"]),
        ("securitycam", "Eufy", [("Indoor Cam C120", 4499), ("SoloCam E40", 8999)], NONE, ["Starlight White", "Midnight Black"]),
    ],
}

QUOTA = {"mobiles": 0.20, "laptops": 0.17, "accessories": 0.23, "cameras": 0.12, "gaming": 0.14, "smart-home": 0.14}

FEATURES = {
    "phone": ["Bright AMOLED display with 120Hz refresh rate", "All-day battery with fast charging", "Pro-grade multi-lens camera system", "Fast 5G connectivity and a smooth chipset", "Premium glass and metal build"],
    "laptop": ["Thin and light design with all-day battery", "Crisp high-resolution display", "Fast SSD storage and quick wake", "Backlit keyboard and precision trackpad", "Wi-Fi 6E and a full set of ports"],
    "headphones": ["Rich, balanced sound with deep bass", "Comfortable memory-foam ear cushions", "Long battery life with quick charge", "Clear call quality with built-in microphones", "Active noise cancellation for focus"],
    "earbuds": ["Compact charging case with extra battery", "Low-latency mode for gaming and video", "IPX4 sweat and splash resistance", "Touch controls and instant pairing", "Clear calls with noise-reducing microphones"],
    "charger": ["Compact GaN design that runs cool", "Fast charging for phones, tablets and laptops", "Built-in surge and overheat protection", "Foldable pins for easy travel"],
    "powerbank": ["High-capacity cells with fast in/out charging", "Multiple ports to charge several devices", "LED indicator and smart power management", "Travel-friendly slim body"],
    "watch": ["Bright always-on display", "Heart-rate, SpO2 and sleep tracking", "Multi-day battery life", "Water-resistant with built-in sports modes", "Bluetooth calling and smart notifications"],
    "camera": ["High-resolution sensor with excellent low-light performance", "Fast and accurate autofocus", "4K video with stabilization", "Wi-Fi and Bluetooth for quick sharing", "Rugged, comfortable grip"],
    "drone": ["Under 250g for easy flying", "Stable 4K camera on a 3-axis gimbal", "Obstacle sensing and return-to-home", "Up to 30 minutes of flight time"],
    "controller": ["Responsive triggers and precise thumbsticks", "Ergonomic grip for long sessions", "Low-latency wireless connection", "Compatible with console, PC and mobile"],
    "console": ["Ultra-fast SSD for near-instant loading", "4K gaming up to 120fps", "Immersive 3D audio", "Large library of exclusive games"],
    "mouse": ["High-precision optical sensor", "Customizable buttons and RGB lighting", "Ultra-light, durable shell", "Long-lasting battery or low-latency wired mode"],
    "keyboard": ["Tactile mechanical switches", "Per-key RGB backlighting", "Hot-swappable keys and sturdy frame", "Compact layout that saves desk space"],
    "speaker": ["Room-filling 360° sound", "Voice assistant with far-field microphones", "Controls your smart home devices", "Compact fabric-wrapped design"],
    "bulb": ["16 million colors and tunable whites", "Schedules, scenes and voice control", "Energy-efficient LED, long lifespan", "Works with Alexa and Google Home"],
    "plug": ["Control appliances from anywhere", "Schedules and countdown timers", "Energy monitoring on supported models", "Compact design that fits tight sockets"],
    "securitycam": ["Full HD video with night vision", "Motion and sound detection alerts", "Two-way audio built in", "Local and cloud storage options"],
}


def infer_type(name, category_slug):
    n = name.lower()
    rules = [("earbud", "earbuds"), ("airpods", "earbuds"), ("airdopes", "earbuds"), ("buds", "earbuds"), ("headphone", "headphones"),
             ("charger", "charger"), ("power bank", "powerbank"), ("powerbank", "powerbank"), ("watch", "watch"), ("drone", "drone"),
             ("mini 3", "drone"), ("mouse", "mouse"), ("keyboard", "keyboard"), ("controller", "controller"), ("echo", "speaker"),
             ("speaker", "speaker"), ("bulb", "bulb"), ("plug", "plug"), ("cam", "securitycam" if category_slug == "smart-home" else "camera")]
    for key, kind in rules:
        if key in n:
            return kind
    return {"mobiles": "phone", "laptops": "laptop", "cameras": "camera", "gaming": "controller", "smart-home": "speaker", "accessories": "headphones"}.get(category_slug, "phone")


def svg_file(kind, color, view, seed):
    return ContentFile(render(kind, color, view, seed).encode("utf-8"))


def add_gallery(product, kind, color, seed, views):
    for pos, view in enumerate(views, start=1):
        extra = ProductImage(product=product, position=pos)
        extra.image.save(f"{product.slug}-{pos + 1}.svg", svg_file(kind, color, view, seed), save=False)
        extra.save()


class Command(BaseCommand):
    help = "Grow the catalog to --total products, each with a multi-image gallery."

    def add_arguments(self, parser):
        parser.add_argument("--total", type=int, default=500)
        parser.add_argument("--seed", type=int, default=7)

    def handle(self, *args, **opts):
        rng = random.Random(opts["seed"])
        total = opts["total"]
        existing = Product.objects.count()
        to_create = max(total - existing, 0)
        categories = {c.slug: c for c in Category.objects.all()}
        for slug, name in [("mobiles", "Mobiles"), ("laptops", "Laptops"), ("accessories", "Accessories"),
                           ("cameras", "Cameras"), ("gaming", "Gaming"), ("smart-home", "Smart Home")]:
            categories.setdefault(slug, Category.objects.get_or_create(slug=slug, defaults={"name": name})[0])

        quotas = {slug: round(to_create * share) for slug, share in QUOTA.items()}
        quotas["accessories"] += to_create - sum(quotas.values())
        created = 0
        taken = set(Product.objects.values_list("slug", flat=True))

        for slug, families in CATALOG.items():
            category, wanted, made, attempts = categories[slug], quotas.get(slug, 0), 0, 0
            while made < wanted and attempts < wanted * 40:
                attempts += 1
                kind, brand, lines, variants, colors = rng.choice(families)
                line, base = rng.choice(lines)
                variant, mult = rng.choice(variants)
                color = rng.choice(colors)
                parts = [brand, line] + ([variant] if variant else [])
                name = " ".join(parts) + f" ({color})"
                pslug = slugify(name)
                if pslug in taken:
                    continue
                taken.add(pslug)
                price = Decimal(round(base * mult * rng.uniform(0.97, 1.03) / 10) * 10 - 1)
                compare = None
                if rng.random() < 0.65:
                    compare = Decimal(round(float(price) * rng.uniform(1.06, 1.3) / 100) * 100 - 1)
                    if compare <= price:
                        compare = None
                stock = rng.choices([0, rng.randint(1, 5), rng.randint(6, 40)], weights=[0.05, 0.12, 0.83])[0]
                feats = rng.sample(FEATURES[kind], k=min(3, len(FEATURES[kind])))
                desc = f"{brand} {line}{' ' + variant if variant else ''} in {color}. " + ". ".join(feats) + "."
                product = Product(category=category, name=name, slug=pslug, brand=brand, description=desc,
                                  specifications=build_specs(kind, name, brand, rng),
                                  price=price, compare_price=compare, stock=stock, is_active=True)
                seed = rng.randint(0, 9999)
                product.image.save(f"{pslug}.svg", svg_file(kind, color, 0, seed), save=False)
                product.save()
                add_gallery(product, kind, color, seed, rng.choice([(1, 2), (1, 2, 3), (1, 3, 2, 3)][:2]))
                made += 1
                created += 1
            self.stdout.write(f"{slug}: +{made}")

        # Backfill specifications for products that have none (e.g. the original seed data).
        spec_rng = random.Random(opts["seed"] + 1)
        filled = 0
        for product in Product.objects.select_related("category").filter(specifications={}):
            kind = infer_type(product.name, product.category.slug)
            product.specifications = build_specs(kind, product.name, product.brand, spec_rng)
            product.save(update_fields=["specifications"])
            filled += 1
        self.stdout.write(f"Specifications added to {filled} products")

        # Give every product that still has a single image a gallery too.
        upgraded = 0
        for product in Product.objects.select_related("category").filter(images__isnull=True):
            kind = infer_type(product.name, product.category.slug)
            color = ANY_COLORS[hash(product.slug) % len(ANY_COLORS)] if kind not in ("phone", "laptop") else (PHONE_COLORS if kind == "phone" else LAPTOP_COLORS)[hash(product.slug) % 5]
            add_gallery(product, kind, color, product.pk, (1, 2, 3))
            upgraded += 1
        self.stdout.write(self.style.SUCCESS(f"Created {created} products; added galleries to {upgraded} existing products. Total: {Product.objects.count()}"))

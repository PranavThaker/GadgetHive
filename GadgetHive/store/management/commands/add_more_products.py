from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand
from django.db import transaction
from store.models import Category, Product
from io import BytesIO
import random

SVG_TEMPLATE = """
<svg xmlns='http://www.w3.org/2000/svg' width='800' height='600'>
  <defs>
    <linearGradient id='g' x1='0' x2='0' y1='0' y2='1'>
      <stop offset='0%' stop-color='{c1}'/>
      <stop offset='100%' stop-color='{c2}'/>
    </linearGradient>
  </defs>
  <rect width='100%' height='100%' fill='url(#g)'/>
  <g fill='rgba(255,255,255,0.9)'>
    <circle cx='120' cy='120' r='90'/>
    <rect x='260' y='240' width='480' height='90' rx='18'/>
  </g>
  <text x='50%' y='50%' dominant-baseline='middle' text-anchor='middle'
        font-family='Segoe UI, Roboto, Arial' font-size='42' fill='#0f172a'>{label}</text>
</svg>
"""

EXTENDED_PRODUCTS = {
    "Mobiles": [
        ("Samsung", "Samsung Galaxy A55", 34990, 39990, "Mid-range Android with great camera and battery life.", False, False),
        ("Nothing", "Nothing Phone 2", 44990, 49990, "Unique design with Glyph interface and clean Android.", False, True),
        ("Motorola", "Motorola Edge 40", 29990, 34990, "5G smartphone with 144Hz display and fast charging.", False, False),
        ("Vivo", "Vivo V29", 39990, 44990, "Camera-focused phone with professional photography features.", False, False),
        ("Realme", "Realme GT Neo 5", 37990, 42990, "Gaming-focused phone with Snapdragon 8+ Gen 1.", False, False),
    ],
    "Laptops": [
        ("ASUS", "ASUS ROG Strix G15", 89990, 99990, "Gaming laptop with RTX 4060 and 165Hz display.", False, True),
        ("Acer", "Acer Swift 3", 64990, 69990, "Ultrabook with Intel i5 and 14-inch FHD display.", False, False),
        ("MSI", "MSI Modern 14", 74990, 79990, "Slim laptop with AMD Ryzen 7 and Radeon graphics.", False, False),
        ("Razer", "Razer Blade 15", 149990, 159990, "Premium gaming laptop with RTX 4070 and QHD display.", False, False),
        ("Lenovo", "Lenovo IdeaPad 3", 44990, 49990, "Budget-friendly laptop for everyday computing.", False, False),
    ],
    "Accessories": [
        ("Sony", "Sony WH-1000XM5", 32990, 37990, "Industry-leading noise cancellation headphones.", False, True),
        ("Apple", "Apple Watch Series 9", 39990, 44990, "Advanced health monitoring and fitness tracking.", False, True),
        ("JBL", "JBL Flip 6", 8990, 9990, "Portable Bluetooth speaker with waterproof design.", False, False),
        ("Corsair", "Corsair K70 RGB", 15990, 17990, "Mechanical gaming keyboard with Cherry MX switches.", False, False),
        ("Samsung", "Samsung T7 Shield", 8990, 9990, "Rugged portable SSD with USB 3.2 Gen 2.", False, False),
        ("DJI", "DJI Mini 3", 49990, 54990, "Ultra-lightweight drone with 4K camera.", False, True),
        ("GoPro", "GoPro Hero 11", 39990, 44990, "Action camera with 5.3K video and HyperSmooth 5.0.", False, False),
        ("Bose", "Bose QuietComfort Earbuds II", 27990, 31990, "True wireless earbuds with noise cancellation.", False, False),
    ],
    "Gaming": [
        ("Sony", "PlayStation 5", 49990, 54990, "Next-gen gaming console with DualSense controller.", True, True),
        ("Microsoft", "Xbox Series X", 47990, 52990, "Most powerful Xbox with 4K gaming and Game Pass.", True, True),
        ("Nintendo", "Nintendo Switch OLED", 29990, 32990, "Handheld console with 7-inch OLED screen.", True, False),
        ("Valve", "Steam Deck", 39990, 44990, "Portable PC gaming handheld with Steam OS.", False, True),
        ("Logitech", "Logitech G Pro X", 12990, 14990, "Professional gaming headset with Blue VO!CE.", False, False),
        ("Razer", "Razer DeathAdder V3", 5990, 6990, "Ultra-lightweight gaming mouse with 30K DPI sensor.", False, False),
    ],
    "Smart Home": [
        ("Amazon", "Amazon Echo Dot 5th Gen", 4990, 5990, "Smart speaker with Alexa voice assistant.", False, False),
        ("Google", "Google Nest Hub", 7990, 8990, "Smart display with Google Assistant and home control.", False, False),
        ("Philips", "Philips Hue Starter Kit", 12990, 14990, "Smart lighting system with color-changing bulbs.", False, False),
        ("Ring", "Ring Video Doorbell", 9990, 11990, "Smart doorbell with HD video and two-way talk.", False, False),
        ("Samsung", "Samsung SmartThings Hub", 8990, 9990, "Central hub for smart home automation.", False, False),
    ],
    "Cameras": [
        ("Canon", "Canon EOS R50", 59990, 64990, "Mirrorless camera with 24.2MP APS-C sensor.", False, False),
        ("Sony", "Sony ZV-E10", 54990, 59990, "Vlogging-focused mirrorless camera with flip screen.", False, True),
        ("Fujifilm", "Fujifilm X-T30 II", 69990, 74990, "Compact mirrorless with classic film simulation.", False, False),
        ("Nikon", "Nikon Z30", 49990, 54990, "Entry-level mirrorless with 4K video capabilities.", False, False),
        ("GoPro", "GoPro Hero 10", 34990, 39990, "Action camera with 5.3K video and 23MP photos.", False, False),
    ]
}

PALETTE = [
    ("#60a5fa", "#3b82f6"),  # blue
    ("#f59e0b", "#f97316"),  # amber/orange
    ("#34d399", "#10b981"),  # green
    ("#f472b6", "#ec4899"),  # pink
    ("#a78bfa", "#8b5cf6"),  # violet
    ("#fbbf24", "#f59e0b"),  # yellow
    ("#10b981", "#059669"),  # emerald
    ("#ef4444", "#dc2626"),  # red
]

def slugify(name: str) -> str:
    return name.lower().replace(" ", "-").replace("(", "").replace(")", "")

def build_svg(label: str, idx: int) -> bytes:
    c1, c2 = PALETTE[idx % len(PALETTE)]
    svg = SVG_TEMPLATE.format(c1=c1, c2=c2, label=label)
    return svg.encode("utf-8")

class Command(BaseCommand):
    help = "Add more diverse products to existing categories and create new categories"

    @transaction.atomic
    def handle(self, *args, **options):
        total_products = 0
        
        for cat_idx, (cat_name, items) in enumerate(EXTENDED_PRODUCTS.items()):
            # Create category if it doesn't exist
            category, created = Category.objects.get_or_create(
                name=cat_name, 
                defaults={
                    "slug": slugify(cat_name),
                    "is_active": True
                }
            )
            
            if created:
                self.stdout.write(f"Created category: {cat_name}")
            
            for idx, (brand, name, price, compare_price, desc, is_featured, is_bestseller) in enumerate(items):
                product, created = Product.objects.get_or_create(
                    slug=slugify(name),
                    defaults={
                        "category": category,
                        "name": name,
                        "brand": brand,
                        "description": desc,
                        "short_description": desc[:100] + "..." if len(desc) > 100 else desc,
                        "price": price,
                        "compare_price": compare_price,
                        "stock": random.randint(5, 25),
                        "sku": f"{slugify(cat_name)[:3].upper()}-{idx+1:03d}",
                        "is_active": True,
                        "is_featured": is_featured,
                        "is_bestseller": is_bestseller,
                        "weight": random.randint(100, 2000),
                        "dimensions": f"{random.randint(5, 20)}x{random.randint(3, 15)}x{random.randint(1, 8)}",
                    },
                )
                
                if created:
                    # Generate SVG image for new products
                    svg_bytes = build_svg(name, idx + cat_idx)
                    product.image.save(
                        f"{product.slug}.svg",
                        ContentFile(svg_bytes),
                        save=True,
                    )
                    total_products += 1
                    self.stdout.write(f"Created product: {name} in {cat_name}")

        self.stdout.write(
            self.style.SUCCESS(
                f"Successfully added {total_products} new products across {len(EXTENDED_PRODUCTS)} categories!"
            )
        )


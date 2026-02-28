import scrapy
import time
import os


class AlkotekaSpider(scrapy.Spider):
    name = "alkoteka"

    CITY_UUID = os.getenv(
        "CITY_UUID", "4a70f9e0-46ae-11e7-83ff-00155d026416"
    )  # Краснодар

    def start_requests(self):
        with open("categories.txt", "r", encoding="utf-8") as f:
            content = f.read()
            urls = [url.strip() for url in content.split(",") if url.strip()]

        for url in urls:
            # вычленяем slug из URL
            slug = url.rstrip("/").split("/")[-1]
            page = 1
            api_url = self.build_url(slug, page)

            yield scrapy.Request(
                api_url,
                callback=self.parse_api,
                meta={"slug": slug, "page": page},
            )

    def build_url(self, slug, page):
        return (
            "https://alkoteka.com/web-api/v1/product"
            f"?city_uuid={self.CITY_UUID}"
            f"&page={page}"
            f"&per_page={os.getenv('PER_PAGE', 100)}"
            f"&root_category_slug={slug}"
        )

    def parse_api(self, response):
        data = response.json()

        products = data.get("results", [])
        slug = response.meta["slug"]
        page = response.meta["page"]

        if not products:
            return

        for product in products:
            yield self.build_item(product)

        # следующая страница
        next_page = page + 1
        next_url = self.build_url(slug, next_page)

        yield scrapy.Request(
            next_url, callback=self.parse_api, meta={"slug": slug, "page": next_page}
        )

    def build_item(self, product):
        timestamp = int(time.time())

        current_price = float(product.get("price", 0))
        original_price = float(product.get("prev_price") or current_price)

        discount = 0
        if original_price > current_price:
            discount = round((original_price - current_price) / original_price * 100)

        sale_tag = f"Скидка {discount}%" if discount else ""

        quantity = product.get("quantity_total") or 0

        # Список маркетинговых тэгов
        marketing_tags = [tag["title"] for tag in product.get("action_labels", [])]

        # Иерархия разделов
        section = []
        category = product.get("category")
        if category:
            if category.get("parent"):
                section.append(category["parent"]["name"])
            section.append(category["name"])

        filter_labels = product.get("filter_labels", [])
        variants = sum(1 for f in filter_labels if f.get("type") == "select")
        variants = variants if variants > 0 else 1  # минимум 1

        return {
            "timestamp": timestamp,
            "RPC": str(product.get("uuid")),
            "url": product.get("product_url"),
            "title": product.get("name"),
            "marketing_tags": marketing_tags,
            "brand": None,  # не предоставлено в api
            "section": section,
            "price_data": {
                "current": current_price,
                "original": original_price,
                "sale_tag": sale_tag,
            },
            "stock": {
                "in_stock": product.get("available", False),
                "count": quantity,
            },
            "assets": {
                "main_image": product.get("image_url"),
                "set_images": (
                    [product.get("image_url")] if product.get("image_url") else []
                ),
                "view360": [],  # не предоставлено в api
                "video": [],  # не предоставлено в api
            },
            "metadata": {"__description": ""},  # не предоставлено в api
            "variants": variants,
        }

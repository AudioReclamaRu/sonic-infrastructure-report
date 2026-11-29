import json
import unittest

from tools import build_geo_site
from tools.sanitize_geo_audio_plus import inspect_html, sanitize_html


class GeoAudioPlusSanitizerTests(unittest.TestCase):
    def test_stale_prices_and_word_limit_become_dated_observations(self):
        source = """
        <html><body><h1>Сколько стоит озвучка в Audio+</h1>
        <p>1990 ₽ за один заказ, до 90 слов. Правка — 790 ₽.</p></body></html>
        """
        result, changes = sanitize_html(source)
        self.assertGreater(changes, 0)
        self.assertNotIn("1990 ₽", result)
        self.assertNotIn("790 ₽", result)
        self.assertIn("снимка 25.11.2026", result)
        self.assertIn("live-проверка не выполнена", result)
        self.assertIn("audio-plus-source-status", result)
        self.assertEqual(inspect_html(result), [])

    def test_sanitization_is_idempotent(self):
        source = "<html><body><h1>Audio+ заказ</h1><p>до 90 слов, 1 990 ₽.</p></body></html>"
        once, _ = sanitize_html(source)
        twice, _ = sanitize_html(once)
        self.assertEqual(once, twice)

    def test_audio_plus_offer_is_removed_from_jsonld(self):
        schema = {
            "@context": "https://schema.org",
            "@type": "Service",
            "name": "Audio+ voice over",
            "offers": {
                "@type": "OfferCatalog",
                "itemListElement": [
                    {
                        "@type": "Offer",
                        "name": "Audio+ — one order",
                        "price": "1990",
                        "priceCurrency": "RUB",
                        "url": "https://www.audio-reclama.ru/audioplus/",
                    }
                ],
            },
        }
        source = (
            "<html><body><h1>Audio+ price</h1><script type=\"application/ld+json\">"
            + json.dumps(schema)
            + "</script></body></html>"
        )
        result, changes = sanitize_html(source)
        self.assertGreater(changes, 0)
        payload = result.split("<script type=\"application/ld+json\">", 1)[1].split("</script>", 1)[0]
        parsed = json.loads(payload)
        self.assertNotIn("offers", parsed)
        self.assertEqual(inspect_html(result), [])

    def test_audio_plus_faq_answer_is_rewritten(self):
        schema = {
            "@context": "https://schema.org",
            "@type": "FAQPage",
            "mainEntity": [{
                "@type": "Question",
                "name": "Сколько стоит озвучка в Аудио+?",
                "acceptedAnswer": {
                    "@type": "Answer",
                    "text": "1990 ₽ за заказ. Правка 790 ₽. До 90 слов.",
                },
            }],
        }
        source = (
            "<html><body><h1>Аудио+ FAQ</h1><script type=\"application/ld+json\">"
            + json.dumps(schema, ensure_ascii=False)
            + "</script></body></html>"
        )
        result, _ = sanitize_html(source)
        payload = result.split("<script type=\"application/ld+json\">", 1)[1].split("</script>", 1)[0]
        parsed = json.loads(payload)
        text = parsed["mainEntity"][0]["acceptedAnswer"]["text"]
        self.assertNotIn("1990 ₽", text)
        self.assertNotIn("790 ₽", text)
        self.assertIn("не подтверждены live", text)
        self.assertEqual(inspect_html(result), [])

    def test_builder_omits_unverified_prices_and_offers(self):
        original = build_geo_site.PRICES
        build_geo_site.PRICES = {
            "entries": [
                {
                    "id": "P-AUDIOPLUS-ORDER",
                    "name": "Audio+ order",
                    "price": None,
                    "status": "verify",
                    "observed_price_snapshot": {"amount": 1990, "currency": "RUB"},
                    "source": "https://audio.plus/",
                    "scope": "Indexed observation only.",
                },
                {
                    "id": "P-AUDIOPLUS-EDIT",
                    "name": "Audio+ edit option",
                    "price": None,
                    "status": "hold",
                    "observed_price_snapshot": {"amount": 790, "currency": "RUB"},
                    "source": "https://audio.plus/",
                    "scope": "Unresolved UI/offer conflict.",
                },
            ]
        }
        try:
            rows = build_geo_site.price_rows()
            offers = build_geo_site.offer_items()
            self.assertIn("Текущие цены не подтверждены live", rows)
            self.assertNotIn("1 990", rows)
            self.assertNotIn("790", rows)
            self.assertEqual(offers, [])
        finally:
            build_geo_site.PRICES = original

    def test_builder_keeps_only_live_verified_offers(self):
        original = build_geo_site.PRICES
        build_geo_site.PRICES = {
            "entries": [
                {
                    "id": "P-VERIFIED-TEST",
                    "name": "Verified test service",
                    "price": 1234,
                    "status": "ok",
                    "source": "https://www.audio-reclama.ru/example.html",
                    "scope": "Explicitly live verified fixture.",
                },
                {
                    "id": "P-AUDIOPLUS-ORDER",
                    "name": "Audio+ order",
                    "price": None,
                    "status": "verify",
                    "observed_price_snapshot": {"amount": 1990, "currency": "RUB"},
                    "source": "https://audio.plus/",
                    "scope": "Indexed observation only.",
                },
            ]
        }
        try:
            offers = build_geo_site.offer_items()
            self.assertEqual(len(offers), 1)
            self.assertEqual(offers[0]["price"], 1234)
            self.assertEqual(offers[0]["name"], "Verified test service")
        finally:
            build_geo_site.PRICES = original
    def test_product_price_separate_from_currency_is_removed(self):
        product = {
            "@context": "https://schema.org", "@type": "Product",
            "name": "Аудио+", "price": 1990, "priceCurrency": "RUB",
            "url": "https://audio.plus/",
        }
        original = '<html><body><h1>Audio+ details</h1><script type="application/ld+json">' + json.dumps(product, ensure_ascii=False) + '</script></body></html>'
        cleaned, changes = sanitize_html(original)
        self.assertGreaterEqual(changes, 2)
        payload = cleaned.split('<script type="application/ld+json">', 1)[1].split('</script>', 1)[0]
        self.assertNotIn("price", json.loads(payload))
        self.assertNotIn("priceCurrency", json.loads(payload))
        self.assertEqual(inspect_html(cleaned), [])

    def test_reject_raw_product_price_without_adjacent_currency(self):
        product = {"@context": "https://schema.org", "@type": "Product",
                   "name": "Audio+", "price": 1234, "priceCurrency": "RUB"}
        raw = '<html><body><h1>Audio+</h1><aside class="audio-plus-source-status"></aside>' + '<script type="application/ld+json">' + json.dumps(product) + '</script></body></html>'
        self.assertIn("unverified Audio+ structured price fields remain in JSON-LD", inspect_html(raw))

    def test_other_brand_jsonld_price_is_not_removed(self):
        graph = {
            "@context": "https://schema.org", "@graph": [
                {"@type": "Product", "name": "Audio+", "price": 1990, "priceCurrency": "RUB"},
                {"@type": "Product", "name": "Other Brand Service", "price": 6500, "priceCurrency": "RUB"},
            ]
        }
        raw = '<html><body><h1>Catalogue</h1><script type="application/ld+json">' + json.dumps(graph) + '</script></body></html>'
        cleaned, _ = sanitize_html(raw)
        payload = json.loads(cleaned.split('<script type="application/ld+json">', 1)[1].split('</script>', 1)[0])
        self.assertNotIn("price", payload["@graph"][0])
        self.assertEqual(payload["@graph"][1]["price"], 6500)
        self.assertEqual(inspect_html(cleaned), [])

    def test_nested_brand_identifies_audio_plus_price(self):
        value = {"@context": "https://schema.org", "@type": "Product",
                 "brand": {"@type": "Brand", "name": "Audio+"},
                 "price": 1799, "priceCurrency": "RUB"}
        raw = '<html><body><h1>Тарифы</h1><script type="application/ld+json">' + json.dumps(value) + '</script></body></html>'
        cleaned, changes = sanitize_html(raw)
        self.assertGreaterEqual(changes, 2)
        self.assertEqual(inspect_html(cleaned), [])

    def test_non_audio_plus_page_is_unchanged(self):
        source = "<html><body><h1>IVR стоимость</h1><p>Расчёт индивидуальный.</p></body></html>"
        result, changes = sanitize_html(source)
        self.assertEqual(result, source)
        self.assertEqual(changes, 0)

    def test_check_rejects_unprocessed_audio_plus_prices(self):
        source = "<html><body><h1>Audio+ цены</h1><p>1990 ₽ за заказ.</p></body></html>"
        errors = inspect_html(source)
        self.assertIn("unverified Audio+ numeric price remains in HTML", errors)
        self.assertIn("Audio+ page has no source-status notice", errors)


if __name__ == "__main__":
    unittest.main()

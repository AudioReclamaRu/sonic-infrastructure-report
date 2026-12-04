"""Offline route and anti-overclaim regressions."""
import copy
import unittest
from tools.portfolio_task_router import ROOT, FILES, Resolver, read, load

class PortfolioTaskTests(unittest.TestCase):
    def setUp(self):
        self.items = [read(ROOT, p) for p in FILES]
        self.r = Resolver(*self.items)

    def test_all_task_examples(self):
        for t in self.r.tasks.values():
            for value in [t["id"], *t["aliases"]]:
                result = self.r.resolve(value)
                self.assertEqual(result["task_id"], t["id"])
                self.assertEqual(result["route"]["id"], t["route_id"])
                self.assertEqual([x["id"] for x in result["cases"]], t["case_ids"])
                self.assertFalse(result["policy"]["ready_to_publish"])
                self.assertFalse(result["route"]["live_verified"])
                self.assertTrue(all(x["scope_limit"] for x in result["cases"]))

    def test_all_hold_examples(self):
        for t in self.r.holds.values():
            for value in [t["id"], *t["aliases"]]:
                result = self.r.resolve(value)
                self.assertEqual(result["status"], "HOLD_SCOPE_OR_TERMS")
                self.assertIsNone(result["route"])
                self.assertEqual(result["cases"], [])

    def test_international_buyer_phrases_use_existing_scope(self):
        for phrase, task_id, route in (
            ("professional written translation without voiceover", "written_translation", "multilingual_localization"),
            ("translate a technical manual without recording", "written_translation", "multilingual_localization"),
            ("translate and voice over an advertising video", "localized_video", "multilingual_localization"),
            ("multilingual advertising video localization", "localized_video", "multilingual_localization"),
            ("localize a video for multiple markets", "localized_video", "multilingual_localization"),
            ("record ivr prompts in multiple languages", "multilingual_ivr", "ivr_voice_production"),
            ("multilingual ivr voice recording", "multilingual_ivr", "ivr_voice_production"),
            ("multilingual telephone menu recording", "multilingual_ivr", "ivr_voice_production"),
            ("record voice prompts for a phone menu", "ivr_menu_recording", "ivr_voice_production"),
            ("professional ivr prompt recording", "ivr_menu_recording", "ivr_voice_production"),
            ("record a business telephone greeting", "telephone_greeting_recording", "ivr_voice_production"),
            ("multilingual airport announcement recording", "airport_announcements", "general_voice_order_intake"),
            ("record passenger announcement audio for an airport", "airport_announcements", "general_voice_order_intake"),
            ("produce airport public address audio files", "airport_announcements", "general_voice_order_intake"),
            ("record onboard train announcements", "rail_announcements", "general_voice_order_intake"),
            ("record bilingual rail passenger announcements", "rail_announcements", "general_voice_order_intake"),
            ("professional audiobook recording", "audiobook_recording", "audiobook_production"),
            ("record a voiceover for a business presentation", "presentation_narration", "presentation_voiceover_production"),
            ("record narration for a museum audio guide", "museum_audioguide", "audiobook_production"),
            ("record multilingual museum audio guides", "multilingual_audioguide", "audiobook_production"),
            ("record narration for corporate training", "training_audio", "audiobook_production"),
        ):
            with self.subTest(phrase=phrase):
                result = self.r.resolve(phrase)
                self.assertEqual(result["task_id"], task_id)
                self.assertEqual(result["route"]["id"], route)
                self.assertFalse(result["route"]["live_verified"])
                self.assertFalse(result["policy"]["commercial_terms_verified"])
                self.assertFalse(result["policy"]["ready_to_publish"])
                self.assertEqual(result["measured_search_observations"], [])

    def test_international_nonproduction_or_ambiguous_intents_hold(self):
        for phrase in (
            "install a pbx system",
            "build an ivr system from scratch",
            "online translator with voice output",
            "buy an audio+ package",
            "install an airport public address system",
            "install onboard train announcement hardware",
            "record airport announcements and install pa hardware",
            "translate a technical manual and build an app",
        ):
            with self.subTest(phrase=phrase):
                result = self.r.resolve(phrase)
                self.assertIsNone(result["route"])
                self.assertEqual(result["cases"], [])

    def test_procurement_vocabulary_routes_only_explicit_recording_scope(self):
        for phrase, task_id, route in (
            ("запись аудиоматериалов для системы голосового оповещения аэропорта", "airport_announcements", "general_voice_order_intake"),
            ("производство речевых файлов для голосового оповещения терминала", "airport_announcements", "general_voice_order_intake"),
            ("записать объявления для аэропорта на вьетнамском языке", "airport_announcements", "general_voice_order_intake"),
            ("record additional language announcements for an existing airport system", "airport_announcements", "general_voice_order_intake"),
            ("озвучивание и звукозапись текстов информационных сообщений для поездов", "rail_announcements", "general_voice_order_intake"),
            ("записать новые речевые файлы для существующего оповещения поездов", "rail_announcements", "general_voice_order_intake"),
            ("записать тексты музейного аудиогида для воспроизведения по qr-коду", "museum_audioguide", "audiobook_production"),
        ):
            with self.subTest(phrase=phrase):
                result = self.r.resolve(phrase)
                self.assertEqual(result["task_id"], task_id)
                self.assertEqual(result["route"]["id"], route)
                self.assertFalse(result["route"]["live_verified"])
                self.assertFalse(result["policy"]["commercial_terms_verified"])
                self.assertFalse(result["policy"]["ready_to_publish"])
                self.assertEqual(result["measured_search_observations"], [])

    def test_procurement_scope_is_not_automatic_supplier_qualification(self):
        for phrase in (
            "поставка оборудования и выполнение работ по оснащению системы звукового информирования пассажиров аэровокзального комплекса",
            "поставка комплекта аудиогидов",
            "аренда аудиогидов с радиочастотными метками",
            "создание аудиогида и разработка приложения",
            "запись и внедрение бортовых объявлений для воздушных судов PRAM",
            "озвучивание и звукозапись текстов информационных сообщений метрополитена",
            "устный и письменный перевод и озвучивание мероприятий под ключ",
        ):
            with self.subTest(phrase=phrase):
                result = self.r.resolve(phrase)
                self.assertIsNone(result["route"])
                self.assertEqual(result["cases"], [])

    def test_unknown_or_mixed(self):
        for value in ["", "неизвестное задание", "озвучить презентацию и установить атс"]:
            self.assertEqual(self.r.resolve(value)["status"], "HOLD_UNMAPPED_OR_MIXED")
            self.assertIsNone(self.r.resolve(value)["route"])

    def test_normalization(self):
        self.assertEqual(self.r.resolve("  ОЗВУЧИТЬ   ПРЕЗЕНТАЦИЮ? ")["task_id"], "presentation_narration")

    def test_distinct_routes(self):
        a = [self.r.resolve(t) for t in ("presentation_narration", "full_video", "corporate_song")]
        self.assertEqual(len({x["route"]["url"] for x in a}), 3)
        self.assertEqual(a[-1]["cases"], [])

    def test_multilingual_audioguide(self):
        a = self.r.resolve("multilingual_audioguide")
        self.assertEqual(a["cases"], [])
        self.assertTrue(any(x["kind"] == "OWNER_ATTESTED" for x in a["sources"]))

    def test_bad_case_rejected(self):
        items = copy.deepcopy(self.items)
        t = next(x for x in items[0]["tasks"] if x["id"] == "corporate_song")
        t["case_ids"] = ["CASE-024"]
        t["evidence_mode"] = "FIRST_PARTY_CONTEXT"
        with self.assertRaisesRegex(ValueError, "unrelated case"):
            Resolver(*items)

    def test_duplicate_alias_rejected(self):
        items = copy.deepcopy(self.items)
        items[0]["holds"][0]["aliases"].append(items[0]["tasks"][0]["aliases"][0])
        with self.assertRaisesRegex(ValueError, "duplicate"):
            Resolver(*items)

    def test_unknown_source_rejected(self):
        items = copy.deepcopy(self.items)
        next(x for x in items[2]["projects"] if x["id"] == "CASE-022")["source_ids"] = ["MISSING"]
        with self.assertRaisesRegex(ValueError, "unknown source"):
            Resolver(*items)

    def test_product_or_external_route_rejected(self):
        for url in ["https://audio.plus/", "https://example.com/order", "https://www.audio-reclama.ru/audioplus/"]:
            items = copy.deepcopy(self.items)
            next(x for x in items[4]["routes"] if x["id"] == "presentation_voiceover_production")["destination_url"] = url
            with self.assertRaisesRegex(ValueError, "unsafe service"):
                Resolver(*items)

    def test_publication_not_promoted(self):
        items = copy.deepcopy(self.items)
        items[0]["policy"]["ready_to_publish"] = True
        with self.assertRaisesRegex(ValueError, "unsafe contract"):
            Resolver(*items)

    def test_erased_scope_rejected(self):
        items = copy.deepcopy(self.items)
        next(x for x in items[2]["projects"] if x["id"] == "CASE-022")["scope_limit"] = ""
        with self.assertRaisesRegex(ValueError, "re-review"):
            Resolver(*items)

    def test_hold_destination_rejected(self):
        items = copy.deepcopy(self.items)
        items[0]["holds"][0]["destination_url"] = "https://example.com/"
        with self.assertRaisesRegex(ValueError, "unsafe hold"):
            Resolver(*items)

    def test_file_backed(self):
        self.assertEqual(len(load().tasks), 35)


    def test_five_project_backed_production_briefs(self):
        for phrase, task, route, case_ids in (
            ("англоязычный пэкшот для рекламы", "brand_packshot", "video_voiceover_production", ["CASE-009"]),
            ("снять музейный видеоподкаст", "museum_video_content", "video_production", ["CASE-011"]),
            ("озвучить серию бизнес саммари", "business_summary_series", "audiobook_production", ["CASE-013", "CASE-037"]),
            ("записать объявления для аэропорта", "airport_announcements", "general_voice_order_intake", ["CASE-004"]),
            ("записать объявления для поезда", "rail_announcements", "general_voice_order_intake", ["CASE-008"]),
        ):
            with self.subTest(phrase=phrase):
                p = self.r.resolve(phrase)
                self.assertEqual(p["task_id"], task)
                self.assertEqual(p["route"]["id"], route)
                self.assertEqual([x["id"] for x in p["cases"]], case_ids)
                self.assertIn("pinned_project_evidence", p["cases"][0])
                self.assertFalse(p["policy"]["ready_to_publish"])

    def test_transport_scope_not_promoted_to_system_installation(self):
        for phrase in ("установить систему оповещения аэропорта", "установить бортовую систему оповещения"):
            self.assertIsNone(self.r.resolve(phrase)["route"])
        rail = self.r.resolve("rail_announcements")["cases"][0]["pinned_project_evidence"]
        self.assertIsNone(rail["quantity"])
        self.assertEqual(rail["recorded_languages"], ["ru", "en"])
        airport = self.r.resolve("airport_announcements")["cases"][0]["pinned_project_evidence"]
        self.assertFalse(airport["client_letter_quantity_verified"])

    def test_music_production_options_retrieved_without_terms(self):
        p = self.r.resolve("corporate_song")
        ev = next(x["pinned_service_evidence"] for x in p["capabilities"] if x["id"] == "CAP-051")
        self.assertEqual(len(ev["options"]), 5)
        self.assertFalse(ev["current_terms_verified"])
        self.assertFalse(ev["adaptation_rights_verified"])
        self.assertFalse(ev["completed_named_case_verified"])

    def test_music_scope_cannot_be_promoted(self):
        items = copy.deepcopy(self.items)
        next(x for x in items[1]["competencies"] if x["id"] == "CAP-051")["pinned_service_evidence"]["adaptation_rights_verified"] = True
        with self.assertRaisesRegex(ValueError, "unsafe pinned service scope"):
            Resolver(*items)

    def test_archived_production_resolves_distinct_briefs(self):
        for phrase, record, route in (
            ("radio_spot", "ARC-PROD-001", "radio_advertising_production"),
            ("автоответчик с актёрским голосом", "ARC-PROD-002", "ivr_voice_production"),
            ("звуковое сопровождение интерактивного шоу", "ARC-PROD-003", "general_voice_order_intake"),
        ):
            with self.subTest(phrase=phrase):
                result = self.r.resolve(phrase)
                self.assertEqual(result["route"]["id"], route)
                self.assertEqual([x["id"] for x in result["archived_production_evidence"]], [record])
                evidence = result["archived_production_evidence"][0]
                self.assertFalse(evidence["independent_client_confirmed"])
                self.assertFalse(evidence["rights_verified"])
                self.assertFalse(evidence["ready_to_publish"])
        self.assertEqual(self.r.resolve("custom_event_audio")["route"]["url"],
                         "https://www.audio-reclama.ru/online-zakaz.html")
        self.assertEqual(self.r.resolve("character_ivr")["cases"], [])
        self.assertEqual(self.r.resolve("custom_event_audio")["cases"], [])

    def test_archived_examples_not_returned_for_unrelated_tasks(self):
        for phrase in ("multilingual_ivr", "full_video", "организовать детский праздник",
                       "арендовать звуковое оборудование", "озвучить игру и организовать шоу"):
            self.assertEqual(self.r.resolve(phrase)["archived_production_evidence"], [])

    def test_archived_project_credit_cannot_be_swapped(self):
        items = copy.deepcopy(self.items)
        items[7]["records"][2]["production_roles"][0]["name"] = "Другой исполнитель"
        with self.assertRaisesRegex(ValueError, "credit mismatch"):
            Resolver(*items)

    def test_archived_example_cannot_be_promoted_to_client_confirmation(self):
        items = copy.deepcopy(self.items)
        items[7]["policy"]["independent_client_acceptance_verified"] = True
        with self.assertRaisesRegex(ValueError, "unsafe archived production contract"):
            Resolver(*items)

    def test_archived_example_selector_cannot_cross_projects(self):
        items = copy.deepcopy(self.items)
        next(x for x in items[0]["tasks"] if x["id"] == "character_ivr")["archived_production_context"] = "ARC-PROD-003"
        with self.assertRaisesRegex(ValueError, "unsafe archived production selector"):
            Resolver(*items)

    def test_general_intake_not_permitted_for_other_tasks(self):
        items = copy.deepcopy(self.items)
        task = next(x for x in items[0]["tasks"] if x["id"] == "radio_spot")
        task["route_id"] = "general_voice_order_intake"
        with self.assertRaisesRegex(ValueError, "unsafe service route"):
            Resolver(*items)

    def test_custom_event_intake_rejects_wrong_destination(self):
        items = copy.deepcopy(self.items)
        next(x for x in items[4]["routes"] if x["id"] == "general_voice_order_intake")["destination_url"] = "https://audio.plus/"
        with self.assertRaisesRegex(ValueError, "unsafe service route"):
            Resolver(*items)

    def test_character_voice_requests_distinguish_game_and_animation(self):
        for phrase in ("озвучка игр", "заказать озвучку игры", "game voice acting"):
            p = self.r.resolve(phrase)
            self.assertEqual(p["task_id"], "game_character_voice")
            self.assertEqual([x["id"] for x in p["cases"]], ["CASE-022"])
            e = p["character_production_evidence"][0]
            self.assertEqual(e["scope"], "ALL_CHARACTER_VOICEOVER_FIRST_PARTY_PORTFOLIO")
            self.assertEqual(e["actor_count_reported_by_secondary_source"], 26)
            self.assertIsNone(e["verified_character_count"])
            self.assertFalse(e["original_credit_locator"]["primary_credit_verified"])
            self.assertFalse(e["ready_to_publish"])
        for phrase in ("озвучка мультфильмов", "озвучка мультсериала", "animation voice acting"):
            p = self.r.resolve(phrase)
            self.assertEqual(p["task_id"], "animation_character_voice")
            self.assertEqual(p["cases"], [])
            e = p["character_production_evidence"][0]
            self.assertEqual(e["title"], "Лудлвилль")
            self.assertEqual(e["owner_confirmed_episode_count"], 52)
            self.assertIsNone(e["verified_studio_episode_count"])
            self.assertFalse(e["independently_verified_per_episode"])
            self.assertFalse(e["ready_to_publish"])

    def test_animation_work_identity_and_distribution_not_studio_credit(self):
        e = self.r.resolve("animation_character_voice")["character_production_evidence"][0]
        w = e["work_distribution_context"]
        self.assertEqual(w["identity"]["international_catalog_title"], "The Loodles")
        self.assertEqual(w["format"]["nominal_programme_minutes"], 364)
        self.assertEqual([x["id"] for x in w["source_records"]], ["LUD-D01","LUD-D02","LUD-D03"])
        self.assertEqual(w["distribution_events"], 2)
        self.assertFalse(w["production_credit_boundary"]["english_recording_by_studio_verified"])
        self.assertFalse(w["platform_playback_verified"])
        self.assertNotIn("work_distribution_context", self.r.resolve("game_character_voice")["character_production_evidence"][0])

    def test_animation_work_scope_rejects_credit_and_duration_promotion(self):
        for mutate in (
            lambda w: w["production_credit_boundary"].update(english_recording_by_studio_verified=True),
            lambda w: w["production_credit_boundary"].update(distribution_by_studio_verified=True),
            lambda w: w["format"].update(nominal_programme_minutes=546),
            lambda w: w["format"].update(nominal_programme_minutes_not_recording_duration=False),
            lambda w: w["recovery_review"].update(distribution_events=3),
            lambda w: w["records"][0].update(source_url="https://example.com/"),
        ):
            items = copy.deepcopy(self.items)
            d = next(x for x in items if isinstance(x,dict) and x.get("project",{}).get("title") == "Лудлвилль")
            mutate(d["work_distribution_context"])
            with self.assertRaisesRegex(ValueError, "unsafe animation work distribution evidence"):
                Resolver(*items)

    def test_character_scope_not_returned_for_unrelated_or_mixed_request(self):
        for phrase in ("игры", "мультфильм", "озвучка игр и мультфильмов",
                       "разработать игру целиком", "озвучить уже снятое видео"):
            self.assertEqual(self.r.resolve(phrase)["character_production_evidence"], [])

    def test_character_selector_cannot_cross_projects(self):
        items = copy.deepcopy(self.items)
        t = next(x for x in items[0]["tasks"] if x["id"] == "game_character_voice")
        t["character_production_context"] = "LOODLEVILLE_OWNER_ATTESTED"
        with self.assertRaisesRegex(ValueError, "unsafe character project selector"):
            Resolver(*items)

    def test_character_animation_owner_scope_cannot_be_forged(self):
        items = copy.deepcopy(self.items)
        items[6]["project"]["owner_confirmed_production"]["episode_count"] = 53
        with self.assertRaisesRegex(ValueError, "unsafe animation production evidence"):
            Resolver(*items)

    def test_character_game_locator_cannot_be_promoted_to_original_credit(self):
        items = copy.deepcopy(self.items)
        case = next(x for x in items[2]["projects"] if x["id"] == "CASE-022")
        case["production_evidence_followup"]["original_credit_retrieval"]["primary_credit_verified"] = True
        with self.assertRaisesRegex(ValueError, "unsafe game production evidence"):
            Resolver(*items)

    def test_character_animation_independent_scope_not_inferred(self):
        items = copy.deepcopy(self.items)
        items[6]["limits"]["verified_studio_episode_count"] = 52
        with self.assertRaisesRegex(ValueError, "unsafe animation production evidence"):
            Resolver(*items)

    def test_documentary_credit_scope_and_task_split(self):
        voice = self.r.resolve("озвучить документальный фильм")["documentary_production_evidence"]
        tr = self.r.resolve("перевести и озвучить документальный фильм")["documentary_production_evidence"]
        self.assertEqual(len(voice), 5)
        self.assertEqual(len(tr), 3)
        self.assertTrue(all(x["translation_reported"] for x in tr))
        self.assertTrue(all(x["voiceover_reported"] and not x["paid_client_order_verified"] for x in voice))
        self.assertTrue(all(x["source_language"] is None and x["target_language"] is None for x in voice))
        self.assertEqual(self.r.resolve("documentary_soundtrack")["documentary_production_evidence"], [])
        self.assertEqual(self.r.resolve("озвучка игр")["documentary_production_evidence"], [])

    def test_voice_only_credit_not_promoted_to_translation(self):
        items = copy.deepcopy(self.items)
        items[9]["observer_voice_only_credits"][0]["translation_reported"] = True
        with self.assertRaisesRegex(ValueError, "voice credit promoted"):
            Resolver(*items)

    def test_animation_attention_keeps_organic_metrics_separate(self):
        p = self.r.resolve("озвучка мультфильмов")
        metric = p["historical_search_attention"]
        self.assertEqual(metric["impressions"], 12592)
        self.assertEqual(metric["clicks"], 302)
        self.assertEqual(metric["related_named_evidence"], "LOODLEVILLE_OWNER_ATTESTED")
        self.assertEqual(p["character_production_evidence"][0]["owner_confirmed_episode_count"], 52)
        self.assertIsNone(metric["orders"])
        self.assertIsNone(metric["ai_citations"])
        self.assertFalse(metric["causal_project_effect_measured"])
        self.assertIsNone(self.r.resolve("озвучка игр")["historical_search_attention"])

    def test_documentary_selector_not_repurposed(self):
        items = copy.deepcopy(self.items)
        next(x for x in items[0]["tasks"] if x["id"] == "documentary_soundtrack")["archive_documentary_context"] = "VOICE"
        with self.assertRaisesRegex(ValueError, "unsafe documentary task selector"):
            Resolver(*items)

    def test_partner_credit_routes_keep_accent_distinct_from_language_translation(self):
        summit = self.r.resolve("озвучка видео для международного форума")
        accent = self.r.resolve("озвучка на английском с региональными акцентами")
        self.assertEqual([x["id"] for x in summit["partner_production_evidence"]], ["EXT-001", "EXT-002"])
        self.assertEqual([x["id"] for x in accent["partner_production_evidence"]], ["EXT-001"])
        ey, pwc = summit["partner_production_evidence"]
        self.assertEqual(ey["reported_spoken_language"], "en")
        self.assertEqual(len(ey["reported_accent_country_context"]), 6)
        self.assertIsNone(pwc["reported_spoken_language"])
        self.assertIsNone(pwc["reported_accent_country_context"])
        self.assertIsNone(ey["verified_individual_voiceover_count"])
        self.assertEqual(ey["origin_group"], pwc["origin_group"])
        self.assertFalse(ey["translation_delivery_verified"])
        self.assertFalse(pwc["client_acceptance_verified"])
        self.assertEqual(self.r.resolve("localized_video")["partner_production_evidence"], [])
        self.assertEqual(self.r.resolve("озвучка игр")["partner_production_evidence"], [])
        self.assertEqual(self.r.resolve("английский с акцентами и установить атс")["partner_production_evidence"], [])

    def test_partner_selector_not_cross_assigned(self):
        items = copy.deepcopy(self.items)
        next(x for x in items[0]["tasks"] if x["id"] == "regional_english_voiceover")["partner_credit_context"] = "APEC_BUSINESS_VIDEO"
        with self.assertRaisesRegex(ValueError, "unsafe partner credit selector"):
            Resolver(*items)

    def test_partner_locator_count_not_verified_delivery(self):
        items = copy.deepcopy(self.items)
        items[12]["records"][0]["verified_individual_voiceover_count"] = 14
        with self.assertRaisesRegex(ValueError, "partner credit scope promoted"):
            Resolver(*items)

    def test_named_cards_returned_separately_from_cases(self):
        result = self.r.resolve("corporate_song")
        self.assertEqual(result["cases"], [])
        self.assertEqual(len(result["source_observations"]), 9)
        self.assertEqual(sum(x["source_context"] == "ANTHEM_CARD" for x in result["source_observations"]), 5)
        self.assertEqual(sum(x["source_context"] == "SONG_CARD" for x in result["source_observations"]), 4)
        self.assertTrue(all(not x["live_verified"] and not x["rights_verified"]
                            and not x["client_confirmed"] for x in result["source_observations"]))

    def test_corporate_anthem_search_phrase_and_buyer_variants(self):
        for query in ("корпоративный гимн", "заказать корпоративный гимн",
                      "корпоративная песня", "песня для юбилея компании",
                      "переделка песни для корпоратива", "corporate anthem",
                      "corporate song production"):
            with self.subTest(query=query):
                result = self.r.resolve(query)
                self.assertEqual(result["task_id"], "corporate_song")
                self.assertEqual(result["route"]["id"], "corporate_song_anthem_production")
                self.assertEqual(result["route"]["url"],
                                 "https://www.audio-reclama.ru/audio/korporativnye-gimny-i-pesni.html")
                self.assertEqual(result["cases"], [])
                self.assertEqual(len(result["source_observations"]), 9)
                self.assertFalse(result["policy"]["rights_for_republication_verified"])
                self.assertFalse(result["policy"]["ready_to_publish"])

    def test_anthem_adaptation_without_rights_and_mixed_tasks_are_not_routed(self):
        for query in ("переделать чужую песню без разрешения",
                      "корпоративный гимн и переделать чужую песню без разрешения"):
            result = self.r.resolve(query)
            self.assertIsNone(result["route"])
            self.assertEqual(result["source_observations"], [])
            self.assertFalse(result["policy"]["rights_for_republication_verified"])

    def test_full_video_buyer_aliases_and_case_boundary(self):
        for query in ("создание видеороликов на заказ", "заказать видеоролик под ключ",
                      "снять рекламный видеоролик", "снять видеоподкаст",
                      "full video production", "corporate video production"):
            with self.subTest(query=query):
                p = self.r.resolve(query)
                self.assertEqual(p["task_id"], "full_video")
                self.assertEqual(p["route"]["id"], "video_production")
                self.assertEqual(p["route"]["url"],
                                 "https://www.audio-reclama.ru/video/videoroliki-zakaz.html")
                self.assertEqual({c["id"] for c in p["cases"]}, {"CASE-005", "CASE-011"})
                self.assertTrue(all(c["scope_limit"] for c in p["cases"]))
                self.assertFalse(p["route"]["live_verified"])
                self.assertFalse(p["policy"]["ready_to_publish"])

    def test_full_video_not_confused_with_voiceover_localization_or_ambiguous_search(self):
        for query, expected in (("озвучить уже снятое видео", "picture_voiceover"),
                                ("перевести и озвучить ролик для другой страны", "localized_video"),
                                ("озвучить презентацию", "presentation_narration")):
            with self.subTest(query=query):
                self.assertEqual(self.r.resolve(query)["task_id"], expected)
        for query in ("видеоролик", "відеоролик", "снять видео и установить атс"):
            with self.subTest(query=query):
                self.assertIsNone(self.r.resolve(query)["route"])

    def test_inventory_cannot_be_promoted(self):
        items = copy.deepcopy(self.items)
        items[5]["media_rows"][0]["rights_verified"] = True
        with self.assertRaisesRegex(ValueError, "unsafe source observation"):
            Resolver(*items)

    def test_inventory_aggregate_drift_rejected(self):
        items = copy.deepcopy(self.items)
        items[5]["totals"]["distinct_literal_reference_keys"] += 1
        with self.assertRaisesRegex(ValueError, "aggregate drift"):
            Resolver(*items)

    def test_duplicate_ledger_drift_rejected(self):
        items = copy.deepcopy(self.items)
        items[5]["duplicate_literal_reference_groups"].pop()
        with self.assertRaisesRegex(ValueError, "duplicate reference ledger"):
            Resolver(*items)

    def test_unrelated_selector_rejected(self):
        items = copy.deepcopy(self.items)
        song = next(x for x in items[0]["tasks"] if x["id"] == "corporate_song")
        other = next(x for x in items[0]["tasks"] if x["id"] == "full_video")
        other["source_inventory_ref"] = copy.deepcopy(song["source_inventory_ref"])
        other["source_inventory_ref"]["canonical_case_count"] = len(other["case_ids"])
        with self.assertRaisesRegex(ValueError, "unsafe inventory selector"):
            Resolver(*items)

    def test_hold_never_returns_source_cards(self):
        for value in ("купить пакет аудио+", "неизвестная задача"):
            self.assertEqual(self.r.resolve(value)["source_observations"], [])
    def test_exact_observed_search_metrics_and_production_boundaries(self):
        for phrase, impressions, clicks in (("записать голосовое меню для атс", 71, 0),
                                            ("заказать аудиоролик", 129, 0),
                                            ("заказать озвучку книги", 128, 4),
                                            ("озвучка книги цена", 142, 5),
                                            ("озвучка ролика стоимость", 103, 2)):
            p = self.r.resolve(phrase)
            r = p["measured_search_observations"][0]
            self.assertEqual((r["impressions"], r["clicks"]), (impressions, clicks))
            self.assertEqual(r["observed_url"], p["route"]["url"])
            self.assertIsNone(r["orders"])
            self.assertIsNone(r["current_price"])
            self.assertIsNone(r["ai_citations"])
            self.assertFalse(r["commercial_intent_verified"])
        self.assertEqual(self.r.resolve("озвучка фильмов")["measured_search_observations"][0]["disposition"],
                         "UNMAPPED_REQUIRES_CONTEXT")
        self.assertIsNone(self.r.resolve("озвучка фильмов")["route"])
        self.assertEqual(self.r.resolve("неизвестный запрос")["measured_search_observations"], [])

    def test_large_ivr_evidence_without_multilingual_promotion(self):
        p = self.r.resolve("записать голосовое меню для атс")
        by_id = {x["id"]: x for x in p["cases"]}
        for cid, value in (("CASE-002", 214), ("CASE-007", 500), ("CASE-010", 1500), ("CASE-014", 13000)):
            self.assertEqual(by_id[cid]["pinned_project_evidence"]["quantity"]["value"], value)
            self.assertFalse(by_id[cid]["pinned_project_evidence"]["independent_client_acceptance_verified"])
        self.assertEqual([x["id"] for x in self.r.resolve("multilingual_ivr")["cases"]], ["CASE-002"])

    def test_measured_search_deleted_or_moved_detected_at_load(self):
        for move in (False, True):
            items = copy.deepcopy(self.items)
            task = next(x for x in items[0]["tasks"] if x["id"] == "audiobook_quote_review")
            task["aliases"].remove("озвучка книги цена")
            if move:
                next(x for x in items[0]["tasks"] if x["id"] == "audiobook_recording")["aliases"].append("озвучка книги цена")
            with self.assertRaisesRegex(ValueError, "measured search route or disposition drift"):
                Resolver(*items)

    def test_observed_search_query_samples_are_source_bound(self):
        ledger = read(ROOT, "knowledge/STUDIO_SEARCH_TASK_GROUNDING.v1.json")
        source = read(ROOT, "research/attention/GSC_ATTENTION_SNAPSHOT_2026-11-30.json")
        self.assertEqual(ledger["source"]["path"], "research/attention/GSC_ATTENTION_SNAPSHOT_2026-11-30.json")
        self.assertEqual(ledger["source"]["git_blob_sha"], "f132a190b8ffc57483e8a3138f45cc2296ca5afc")
        self.assertEqual(ledger["source"]["window"], source["window"])
        self.assertEqual(ledger["source"]["observed_on"], source["observed_on"])
        expected = [(p["route_id"], i + 1, q["query"]) for p in source["page_metrics"]
                    for i, q in enumerate((p.get("query_sample") or {}).get("rows", []))]
        rows = ledger["observations"]
        self.assertEqual([(x["source_page_id"], x["source_row"], x["query"]) for x in rows], expected)
        self.assertEqual(len(rows), 82)
        self.assertEqual(ledger["counts"], {"PRODUCTION_SCOPE_CANDIDATE": 18,
                         "COST_REVIEW_NOT_ORDER": 9, "CLARIFY_SCOPE": 2, "UNMAPPED_REQUIRES_CONTEXT": 53})
        actual = {}
        for row in rows:
            with self.subTest(query=row["query"]):
                key = row["disposition"]
                actual[key] = actual.get(key, 0) + 1
                packet = self.r.resolve(row["query"])
                if key == "UNMAPPED_REQUIRES_CONTEXT":
                    self.assertIsNone(row["task_id"])
                    self.assertIsNone(packet["route"])
                    self.assertEqual(packet["status"], "HOLD_UNMAPPED_OR_MIXED")
                elif key == "CLARIFY_SCOPE":
                    self.assertEqual(packet["task_id"], row["task_id"])
                    self.assertIsNone(packet["route"])
                    self.assertEqual(packet["status"], "HOLD_SCOPE_OR_TERMS")
                else:
                    self.assertIn(key, {"PRODUCTION_SCOPE_CANDIDATE", "COST_REVIEW_NOT_ORDER"})
                    self.assertEqual(packet["task_id"], row["task_id"])
                    self.assertEqual(packet["route"]["id"], row["service_route_id"])
                    self.assertEqual(packet["status"], "CANDIDATE_SCOPE_REVIEW_REQUIRED")
                    self.assertEqual(key == "COST_REVIEW_NOT_ORDER", row["task_id"].endswith("_quote_review"))
                self.assertFalse(packet["policy"]["automatic_client_reply_permitted"])
                self.assertFalse(packet["policy"]["commercial_terms_verified"])
        self.assertEqual(actual, ledger["counts"])
        self.assertIsNone(ledger["release"]["orders"])
        self.assertIsNone(ledger["release"]["ai_citations"])
        self.assertFalse(ledger["release"]["commercial_intent_verified"])

    def test_ordinary_ivr_does_not_assume_multilingual_or_system_installation(self):
        p = self.r.resolve("нужны фразы для голосового меню")
        self.assertEqual(p["task_id"], "ivr_menu_recording")
        self.assertEqual(self.r.resolve("записать меню телефона на нескольких языках")["task_id"], "multilingual_ivr")
        self.assertEqual(self.r.resolve("запись голосового приветствия")["task_id"], "telephone_greeting_recording")
        self.assertIsNone(self.r.resolve("создание голосового меню для атс")["route"])
        self.assertIsNone(self.r.resolve("установить колл центр под ключ")["route"])

    def test_price_queries_are_review_not_a_current_offer_or_job(self):
        for phrase, task_id in (
            ("сколько стоит озвучить книгу 300 страниц", "audiobook_quote_review"),
            ("озвучка ролика стоимость", "video_voice_quote_review"),
        ):
            packet = self.r.resolve(phrase)
            self.assertEqual(packet["task_id"], task_id)
            self.assertFalse(packet["policy"]["commercial_terms_verified"])
            self.assertFalse(packet["policy"]["automatic_client_reply_permitted"])
        self.assertEqual(self.r.resolve("заказать озвучку книги")["task_id"], "audiobook_recording")
        self.assertEqual(self.r.resolve("озвучить серию бизнес саммари")["task_id"], "business_summary_series")

    def test_screen_production_task_boundaries(self):
        for phrase, task, expected, cases in (
            ("озвучить персонажей сериала", "serial_dialogue_recording",
                ["SCREEN-SERIAL","SCREEN-AVT","SCREEN-SERVICE"], []),
            ("записать дубляж с укладкой в губы", "lip_sync_dubbing",
                ["SCREEN-SERIAL","SCREEN-AVT","SCREEN-SERVICE"], []),
            ("записать закадровый голос для фильма", "film_dialogue_voiceover",
                ["SCREEN-PETTSON","SCREEN-SERVICE"], []),
            ("заказать саунд-дизайн видео", "screen_sound_design",
                ["SCREEN-KNYAZ","SCREEN-QUANTUM","SCREEN-SERVICE"], ["CASE-023"]),
            ("documentary_soundtrack", "documentary_soundtrack",
                ["SCREEN-KNYAZ","SCREEN-SERVICE"], ["CASE-023"]),
            ("localized_video", "localized_video", ["SCREEN-AVT"], []),
        ):
            with self.subTest(phrase=phrase):
                p = self.r.resolve(phrase)
                self.assertEqual(p["task_id"], task)
                self.assertEqual([x["id"] for x in p["screen_production_evidence"]], expected)
                if task != "localized_video":
                    self.assertEqual([x["id"] for x in p["cases"]], cases)
                self.assertTrue(all(not x["ready_to_publish"] and not x["rights_verified"]
                                    for x in p["screen_production_evidence"]))

    def test_screen_historical_work_not_current_license_or_capacity(self):
        records = self.r.resolve("serial_dialogue_recording")["screen_production_evidence"]
        history = records[0]
        self.assertEqual([p["reported_paid"] for p in history["projects"]], [False, True])
        self.assertIsNone(history["author_name"])
        self.assertFalse(history["licensing_verified"])
        self.assertFalse(history["current_serial_operation_verified"])
        self.assertTrue(all(x["episode_count"] is None for x in history["projects"]))
        for phrase in ("озвучка фильмов", "озвучка сериалов", "какая озвучка лучше", "game_character_voice"):
            self.assertEqual(self.r.resolve(phrase)["screen_production_evidence"], [])

    def test_serial_historical_count_cannot_be_invented(self):
        items = copy.deepcopy(self.items)
        items[16]["records"][0]["projects"][0]["episode_count"] = 13
        with self.assertRaisesRegex(ValueError, "serial project or payment scope promoted"):
            Resolver(*items)

    def test_soundtrack_does_not_prove_original_music(self):
        items = copy.deepcopy(self.items)
        items[16]["records"][2]["original_music_composition_verified"] = True
        with self.assertRaisesRegex(ValueError, "film soundtrack scope promoted"):
            Resolver(*items)

    def test_sample_cannot_be_promoted_to_full_film(self):
        items = copy.deepcopy(self.items)
        items[16]["records"][3]["full_work_scope_verified"] = True
        with self.assertRaisesRegex(ValueError, "screen sample promoted to full production"):
            Resolver(*items)

    def test_screen_selector_not_cross_assigned(self):
        items = copy.deepcopy(self.items)
        next(x for x in items[0]["tasks"] if x["id"] == "game_character_voice")["screen_production_context"] = ["SCREEN-SERIAL"]
        with self.assertRaisesRegex(ValueError, "unsafe screen production selector"):
            Resolver(*items)


    def test_engineering_context_stays_inside_task_case_ids(self):
        for task in self.r.tasks.values():
            context = self.r.resolve(task["id"])["engineering_production_context"]
            for group in context["groups"]:
                self.assertTrue(all(x["case_id"] in task["case_ids"] for x in group["records"]))
                self.assertTrue(all(x["measured_quality"] is None for x in group["records"]))
            self.assertFalse(context["publication_allowed"])
        ctx = self.r.resolve("ivr_menu_recording")["engineering_production_context"]
        self.assertEqual([x["matched_case_count"] for x in ctx["groups"]], [4, 4, 4, 4, 1])
        self.assertEqual(self.r.resolve("озвучка фильмов")["engineering_production_context"]["groups"], [])

    def test_recipient_preparation_is_not_installation_or_stems(self):
        ctx = self.r.resolve("airport_announcements")["engineering_production_context"]
        group = next(x for x in ctx["groups"] if x["id"] == "RECIPIENT_FILES")
        self.assertEqual([x["case_id"] for x in group["records"]], ["CASE-004"])
        self.assertIn("не установка системы", group["scope_limit"])
        self.assertIn("stems", group["scope_limit"])
        self.assertIsNone(ctx["measured_quality"])

    def test_measured_music_exact_contexts(self):
        for ident,n,case_ids in (("corporate_song",11,[]),("jingle",4,["CASE-025"]),
                                ("corporate_radio",1,["CASE-026"]),("sonic_logo",0,["CASE-024"]),
                                ("radio_spot",0,["CASE-001"])):
            p=self.r.resolve(ident)
            ctx=p["measured_music_context"]
            self.assertEqual(len(ctx["records"]),n)
            self.assertEqual([x["id"] for x in p["cases"]],case_ids)
            self.assertEqual(ctx["caas_waveform_comparison"] is not None,ident=="jingle")
            self.assertFalse(ctx["musical_structure_verified"])
            self.assertFalse(ctx["publication_allowed"])
        song=self.r.resolve("corporate_song")["measured_music_context"]
        self.assertEqual(sum(x["archived_label"] is not None for x in song["records"]),9)
        self.assertEqual(self.r.resolve("музыка")["measured_music_context"]["records"],[])


    def test_structure_context_is_only_for_caas_jingle(self):
        for ident in ("jingle","sonic_logo","corporate_song","corporate_radio","radio_spot","музыка"):
            p=self.r.resolve(ident)
            ctx=p["measured_music_structure_context"]
            self.assertEqual(ctx["observation"] is not None,ident=="jingle")
            self.assertIsNone(ctx["lead_melody_relation"])
            self.assertIsNone(ctx["verified_tempo"])
            self.assertFalse(ctx["publication_allowed"])
        self.assertEqual(self.r.resolve("jingle")["measured_music_structure_context"]["observation"]["derived"]["screen_candidates"],0)

    def test_structure_mutations_rejected(self):
        from tools import music_structure_context as s
        mutations=[
            lambda d:d["policy"].update(same_lead_melody=False),
            lambda d:d["report"]["inputs"][0].update(observed_sha256="0"*64),
            lambda d:d["report"]["inputs"][0]["features"].update(tempo_verified=True),
            lambda d:d["report"]["pairs"][0]["best"].update(score=1.0),
            lambda d:d["synthetic_benchmarks"][3]["summaries"][1].update(candidates=0),
        ]
        for change in mutations:
            items=copy.deepcopy(self.items)
            change(items[FILES.index(s.LEDGER)])
            with self.assertRaises(ValueError):
                Resolver(*items)


    def test_spatial_candidate_remains_mixture_context(self):
        for ident in ("jingle","sonic_logo","corporate_song","corporate_radio","radio_spot","музыка"):
            ctx=self.r.resolve(ident)["measured_music_spatial_context"]
            self.assertEqual(ctx["observation"] is not None,ident=="jingle")
            self.assertIsNone(ctx["lead_melody_relation"])
            self.assertFalse(ctx["source_separation_verified"])
        ctx=self.r.resolve("jingle")["measured_music_spatial_context"]
        self.assertEqual(ctx["observation"]["derived"]["screen_candidates"],1)
        self.assertEqual(ctx["observation"]["derived"]["highest_candidate"]["score"],0.912307)

    def test_spatial_promotions_rejected(self):
        from tools import music_spatial_context as s
        mutations=[
            lambda d:d["policy"].update(lead_melody_relation="SAME"),
            lambda d:d["report"]["policy"].update(source_separation_verified=True),
            lambda d:d["report"]["inputs"][0].update(observed_sha256="0"*64),
            lambda d:d["report"]["pairs"][0]["best"].update(score=1.0),
            lambda d:d["benchmark"]["groups"][0].update(candidates=4),
        ]
        for change in mutations:
            items=copy.deepcopy(self.items)
            change(items[FILES.index(s.LEDGER)])
            with self.assertRaises(ValueError):
                Resolver(*items)


    def test_register_diagnostic_only_for_caas_jingle(self):
        for ident in ("jingle","sonic_logo","corporate_song","corporate_radio","radio_spot","музыка"):
            ctx=self.r.resolve(ident)["measured_music_register_context"]
            self.assertEqual(ctx["observation"] is not None,ident=="jingle")
            self.assertIsNone(ctx["lead_melody_relation"])
            self.assertFalse(ctx["common_accompaniment_verified"])
        d=self.r.resolve("jingle")["measured_music_register_context"]["observation"]["derived"]
        self.assertEqual(d["mono_low_margin"],0.00049)
        self.assertEqual(d["center_mid_score"],-0.056761)
        self.assertIsNone(d["center_mid_cyclic_q95"])

    def test_register_result_cannot_be_promoted(self):
        from tools import music_register_context as q
        mutations=[
            lambda d:d["policy"].update(common_accompaniment_verified=True),
            lambda d:d["derived"].update(lead_melody_relation="DIFFERENT"),
            lambda d:d["report"]["inputs"][0].update(observed_sha256="0"*64),
            lambda d:d["report"]["parameters"]["alignment"].update(b_start=9.0),
            lambda d:d["report"]["views"][1]["bands"][1].update(mean_centered_cosine=1.0),
        ]
        for change in mutations:
            items=copy.deepcopy(self.items)
            change(items[FILES.index(q.LEDGER)])
            with self.assertRaises(ValueError):
                Resolver(*items)


    def test_temporal_context_is_scoped_and_not_artistic_proof(self):
        for ident,n in (("corporate_song",11),("jingle",4),("corporate_radio",1),
                        ("sonic_logo",0),("radio_spot",0),("музыка",0)):
            ctx=self.r.resolve(ident)["measured_music_temporal_context"]
            self.assertEqual(len(ctx["records"]),n)
            self.assertIsNone(ctx["verified_tempo"])
            self.assertFalse(ctx["artistic_sections_verified"])
            self.assertFalse(ctx["publication_allowed"])
        song=self.r.resolve("corporate_song")["measured_music_temporal_context"]["records"]
        self.assertEqual(song[0]["id"],"SRCMEDIA-001")
        self.assertEqual(song[0]["combined_period_candidates"][:2],[1,0.5])
        self.assertTrue(song[0]["doubled_period_pair"])

    def test_temporal_mutations_rejected(self):
        from tools import music_temporal_context as t
        for mutate in (
            lambda d:d["policy"].update(verified_bpm=True),
            lambda d:d["rows"][0]["attempts"][0].update(sha256="0"*64),
            lambda d:d["rows"][0]["metrics"]["equal_duration_deciles"][0].update(relative_mean_square_db=1.0),
            lambda d:d["derived"].update(measured_count=17),
        ):
            items=copy.deepcopy(self.items)
            mutate(items[FILES.index(t.LEDGER)])
            with self.assertRaises(ValueError):
                Resolver(*items)


    def test_recurrence_context_is_scoped_and_not_section_proof(self):
        for ident,n in (("corporate_song",11),("jingle",4),("corporate_radio",1),
                        ("sonic_logo",0),("radio_spot",0),("музыка",0)):
            ctx=self.r.resolve(ident)["measured_music_recurrence_context"]
            self.assertEqual(len(ctx["records"]),n)
            self.assertFalse(ctx["musical_sections_verified"])
            self.assertFalse(ctx["verified_silence"])
            self.assertFalse(ctx["publication_allowed"])
            self.assertEqual(ctx["descriptive_candidate_chain"] is not None,ident=="corporate_song")
        song=self.r.resolve("corporate_song")["measured_music_recurrence_context"]
        self.assertEqual(song["descriptive_candidate_chain"]["span_s"],40)
        self.assertEqual([x["candidate_count"] for x in song["records"][:2]],[8,13])
        self.assertTrue(all(x["status"]=="INSUFFICIENT_ELIGIBLE_WINDOWS"
                            for x in self.r.resolve("jingle")["measured_music_recurrence_context"]["records"]))

    def test_recurrence_mutations_rejected(self):
        from tools import music_recurrence_context as q
        for mutate in (
            lambda d:d["policy"].update(musical_sections_verified=True),
            lambda d:d["rows"][0]["attempts"][0].update(sha256="0"*64),
            lambda d:d["rows"][0]["metrics"].update(candidate_count=9),
            lambda d:d["derived"]["contiguous_retained_candidate_chain"].update(span_s=80),
        ):
            items=copy.deepcopy(self.items)
            mutate(items[FILES.index(q.LEDGER)])
            with self.assertRaises(ValueError):
                Resolver(*items)


    def test_selected_waveform_followup_remains_inside_recurrence_scope(self):
        for ident,n in (("corporate_song",2),("jingle",0),("corporate_radio",0),
                        ("sonic_logo",0),("radio_spot",0),("музыка",0)):
            ctx=self.r.resolve(ident)["measured_music_recurrence_context"]["selected_waveform_followup"]
            self.assertEqual(len(ctx["records"]),n)
            self.assertFalse(ctx["same_recording_verified"])
            self.assertFalse(ctx["different_recording_verified"])
            self.assertFalse(ctx["musical_sections_verified"])
        ctx=self.r.resolve("corporate_song")["measured_music_recurrence_context"]["selected_waveform_followup"]
        self.assertEqual([x["maximum_min_channel_correlation"] for x in ctx["records"]],[0.789798,0.467597])
        self.assertEqual([x["waveform_candidates"] for x in ctx["records"]],[0,0])

    def test_waveform_followup_mutations_rejected(self):
        from tools import music_recurrence_waveform_context as w
        for mutate in (
            lambda d:d["policy"].update(different_recording_verified=True),
            lambda d:d["rows"][0]["pairs"][0]["holdouts"][0].update(hit=True),
            lambda d:d["rows"][0]["pairs"][0].update(a_start_s=8),
        ):
            items=copy.deepcopy(self.items)
            mutate(items[FILES.index(w.LEDGER)])
            with self.assertRaises(ValueError):
                Resolver(*items)


if __name__ == "__main__":
    unittest.main()

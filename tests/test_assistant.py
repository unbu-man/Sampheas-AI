from io import BytesIO
import unittest
from unittest.mock import patch

from sampheas_ai.assistant import InterviewAssistant, load_assistant
from sampheas_ai.chat_model import GemmaServer, InterviewGenerator, scenario_checklist
from sampheas_ai.scenario_routing import route_scenario


class AssistantTests(unittest.TestCase):
    def setUp(self):
        self.assistant = load_assistant()

    def test_streamed_cpu_reply_requires_a_completion_signal(self):
        server = GemmaServer("http://127.0.0.1:8089", stream=True)
        chunk = b'data: {"choices":[{"delta":{"content":"reply"},"finish_reason":null}]}\n'
        with patch("sampheas_ai.chat_model.urlopen", return_value=BytesIO(chunk + b"data: [DONE]\n")):
            self.assertEqual(server.request([], False, 8), "reply")
        with patch("sampheas_ai.chat_model.urlopen", return_value=BytesIO(chunk)):
            with self.assertRaises(ConnectionError):
                server.request([], False, 8)

    def test_exact_reference_keeps_curated_answer(self):
        def unexpected_generation(_):
            self.fail("An exact reference should be returned directly.")

        reply = self.assistant.answer("DA-006", "junior_data_analyst", unexpected_generation)
        expected = next(reference for reference in self.assistant.references if reference.id == "DA-006")
        self.assertEqual(reply["status"], "answered")
        self.assertEqual(reply["answer"], expected.answer)

    def test_behavioral_reference_exposes_only_the_sample_in_answer_mode(self):
        reference = next(row for row in self.assistant.references if row.id == "BKH-002")
        self.assertTrue(reference.candidate_answer)
        self.assertTrue(reference.feedback)
        reply = self.assistant.answer(reference.id, reference.role_id)
        self.assertEqual(reply["answer"], reference.answer)
        self.assertNotIn("candidate_answer", reply["sources"][0])
        self.assertNotIn("feedback", reply["sources"][0])

    def test_novel_question_uses_actual_query_for_generation(self):
        question = "តើខ្ញុំគួរធ្វើដូចម្តេចពេលរកឃើញតម្លៃលក់បាត់ក្នុង Excel?"
        model_answer = "ខ្ញុំនឹងផ្ទៀងផ្ទាត់ទិន្នន័យជាមួយឯកសារដើមមុនកែតម្រូវ។"

        def generate(messages):
            self.assertIn(question, messages[-1]["content"])
            return model_answer

        result = self.assistant.answer(question, "junior_data_analyst", generate)
        self.assertEqual(result["status"], "generated")
        self.assertEqual(result["answer"], model_answer)

    def test_empty_generation_keeps_labeled_grounded_fallback(self):
        question = "តើខ្ញុំគួរធ្វើដូចម្តេចពេលរកឃើញតម្លៃលក់បាត់ក្នុង Excel?"
        expected = self.assistant.answer(question, "junior_data_analyst")
        self.assertEqual(self.assistant.answer(question, "junior_data_analyst", lambda _: ""), expected)
        self.assertIn(expected["status"], {"related", "clarify"})

    def test_khmer_paraphrase_retrieves_relevant_role_example(self):
        question = "បុគ្គលិកស្នើកែទិន្នន័យរបស់នាយកដ្ឋាននៅក្នុងថតរួម។ តើសិទ្ធិនេះត្រូវអនុញ្ញាតដោយអ្នកណា?"
        plan = load_assistant("guarded").prepare(question, "it_support_staff")
        self.assertIn("BKH-008", {reference.id for reference in plan.context})
        self.assertTrue(all(ref.role_id in {"it_support_staff", "all_positions"} for ref in plan.context))

    def test_strong_question_match_keeps_the_original_generation_context(self):
        question = "អតិថិជនទូរស័ព្ទមកសុំប្រាក់វិញ តែខ្ញុំមិនមានសិទ្ធិអនុម័ត។ តើគួរតាមដានដូចម្តេច?"
        previous = InterviewAssistant(self.assistant.references, retrieval="legacy")
        baseline = previous.prepare(question, "customer_service")
        self.assertTrue(baseline.context)
        self.assertEqual(load_assistant("guarded").prepare(question, "customer_service"), baseline)

    def test_unrelated_query_does_not_receive_an_interview_example(self):
        plan = load_assistant("guarded").prepare("តើអាកាសធាតុនៅភ្នំពេញយ៉ាងម៉េច?", "junior_data_analyst")
        self.assertFalse(plan.context)
        self.assertEqual(plan.fallback["status"], "clarify")

    def test_two_step_generator_delivers_only_the_khmer_answer(self):
        steps = []
        final = "ខ្ញុំនឹងពិនិត្យឯកសារដើម និងជូនដំណឹងដល់ក្រុម។"

        class Backend:
            def generate_batch(self, conversations, thinking, max_new_tokens):
                steps.append((conversations, thinking, max_new_tokens))
                return ["Check the source and notify the team." if len(steps) == 1 else final]

        messages = self.assistant.prepare("តើខ្ញុំគួរធ្វើដូចម្តេចបើរបាយការណ៍ខុស?").messages
        self.assertEqual(InterviewGenerator(Backend())(messages), final)
        self.assertIn("answer in English", steps[0][0][0][0]["content"])
        self.assertIn("Check the source and notify the team.", steps[1][0][0][-1]["content"])
        self.assertFalse(any(step[1] for step in steps))

    def test_review_addresses_the_question_before_khmer_rendering(self):
        question = "តើអ្នកនឹងផ្ទៀងផ្ទាត់ និងជូនដំណឹងដូចម្តេច?"
        draft = "I would check the source."
        reviewed = "I would check the source and notify the team before the report goes out."
        final = "ខ្ញុំនឹងពិនិត្យប្រភព ហើយជូនដំណឹងដល់ក្រុមមុនចេញរបាយការណ៍។"
        prompts = []

        class Backend:
            def generate_batch(self, conversations, thinking, max_new_tokens):
                prompts.append(conversations[0][-1]["content"])
                return [[draft, reviewed, final][len(prompts) - 1]]

        messages = self.assistant.prepare(question).messages
        self.assertEqual(InterviewGenerator(Backend(), review=True)(messages), final)
        self.assertIn("list the separate requests", prompts[0])
        self.assertIn(question, prompts[1])
        self.assertIn(draft, prompts[1])
        self.assertIn(reviewed, prompts[2])
        self.assertIn("every check, every condition", prompts[2])

    def test_review_and_render_use_only_the_actual_question_and_draft(self):
        user_prompt = "Interview role\nData Analyst\n\nUser's question\nHow would you verify this?"
        reference = "Reference examples for background\nAn unrelated scenario uses 123 items."
        prompts = []

        class Backend:
            def generate_batch(self, conversations, thinking, max_new_tokens):
                prompts.append(conversations[0][-1]["content"])
                return ["Check the original source."]

        messages = [{"role": "system", "content": "Answer the actual question in natural Khmer."},
                    {"role": "user", "content": f"{user_prompt}\n\n{reference}"}]
        InterviewGenerator(Backend(), review=True)(messages)
        self.assertIn("123 items", prompts[0])
        self.assertTrue(all(user_prompt in prompt and "123 items" not in prompt for prompt in prompts[1:]))

    def test_final_review_only_replaces_answers_with_a_marked_khmer_revision(self):
        original = "ខ្ញុំនឹងពិនិត្យកាលបរិច្ឆេទ។"
        improved = "ខ្ញុំនឹងផ្ទៀងផ្ទាត់កាលបរិច្ឆេទ ហើយរក្សាទុកតម្លៃដើម។"
        prompts = []

        class Backend:
            def generate_batch(self, conversations, thinking, max_new_tokens):
                prompts.append(conversations)
                if len(prompts) == 4:
                    return [f"REVISE\n{improved}", "KEEP", "REVISE\nEnglish only"]
                return [original] * len(conversations)

        messages = self.assistant.prepare("តើអ្នកនឹងផ្ទៀងផ្ទាត់កាលបរិច្ឆេទដោយរបៀបណា?").messages
        generator = InterviewGenerator(Backend(), review=True, final_review=True)
        self.assertEqual(generator.generate_batch([messages] * 3), [improved, original, original])
        self.assertIn(original, prompts[-1][0][-1]["content"])

    def test_scenario_checks_follow_the_actual_question(self):
        batches = []

        class Backend:
            def generate_batch(self, conversations, thinking, max_new_tokens):
                batches.append(conversations)
                return ["Draft answer."] * len(conversations)

        stock = self.assistant.prepare("ខ្ញុំឃើញកេសខូច។ តើគួរកត់ត្រាអ្វីខ្លះ?", "warehouse_assistant").messages
        other = self.assistant.prepare("សូមពន្យល់អំពីការសម្ភាសន៍ការងារ។").messages
        other[1]["content"] += "\n\nReference examples for background\nខ្ញុំឃើញកេសខូច។"
        InterviewGenerator(Backend(), review=True, scenario_guidance=True).generate_batch([stock, other])
        self.assertIn("quantity of affected units or cartons", batches[0][0][1]["content"])
        self.assertIn("quantity of affected units or cartons", batches[1][0][0]["content"])
        self.assertNotIn("Scenario checklist", batches[0][1][1]["content"])
        self.assertNotIn("Scenario checklist", batches[1][1][0]["content"])

    def test_detailed_checks_cover_request_purpose_gaps_and_save_verification(self):
        cases = (
            ("អាចផ្ញើពិន្ទុសម្ភាសន៍ទៅផ្នែកផ្សេងទៀតទេ?", "why they need the records"),
            ("មានពេល ៧០ នាទី និងចន្លោះ ៣ នាទីរវាងការណាត់ជួប។", "n - 1 gaps"),
            ("អ្នកគ្រប់គ្រងមិនអាចកែឯកសាររួមបាន។", "reopen that same file"),
        )
        for question, expected in cases:
            with self.subTest(question=question):
                self.assertIn(expected, scenario_checklist(question, detailed=True))
                self.assertNotIn(expected, scenario_checklist(question))

    def test_interview_notes_take_precedence_over_shared_file_phrases(self):
        request = "ប្រធានក្រុមសុំច្បាប់ចម្លងកំណត់ចំណាំសម្ភាសន៍ពីឯកសាររួម ដើម្បីផ្ញើទៅអ្នកផ្សេង។"
        self.assertEqual(route_scenario(request)[0], "candidate_disclosure")
        check = scenario_checklist(request, detailed=True, routing=True)
        self.assertIn("why the requester needs it", check)
        self.assertNotIn("reopen", check)

    def test_copy_alone_does_not_imply_a_shared_file_problem(self):
        self.assertEqual(scenario_checklist("តើអាចសុំច្បាប់ចម្លងបានទេ?", detailed=True, routing=True), "")
        self.assertEqual(route_scenario("បើកឯកសាររួមបាន តែពេលកែវាមិនអាចរក្សាទុក។")[0], "shared_files")

    def test_version_conflict_precedes_file_permission_check(self):
        question = "ការកែរបស់មិត្តខ្ញុំបាត់ពីឯកសាររួម។ តើសិទ្ធិចូលគ្រប់គ្រាន់ឬទេ?"
        self.assertEqual(route_scenario(question)[0], "shared_versions")
        self.assertIn("both edits survived", scenario_checklist(question, detailed=True, routing=True))

    def test_recording_denial_has_a_concrete_safe_substitute(self):
        question = "ក្រុមចង់ចម្លងសំឡេងថតសម្ភាសន៍ ប៉ុន្តែបេក្ខជនបដិសេធ។ តើអាចប្រើអ្វីក្នុងវគ្គបណ្តុះបណ្តាល?"
        self.assertEqual(route_scenario(question, complete=True)[0], "interview_recording")
        checklist = scenario_checklist(question, detailed=True, routing=True, completion=True)
        self.assertIn("fictional script", checklist)
        self.assertIn("staged recording with consenting participants", checklist)

    def test_final_khmer_render_preserves_the_reopen_check(self):
        calls = []

        class Backend:
            def generate_batch(self, conversations, thinking, max_new_tokens):
                calls.append(conversations[0][-1]["content"])
                return ["Draft answer."]

        messages = self.assistant.prepare("តើត្រូវសាកល្បងអ្វីបើអ្នកប្រើប្រាស់កែឯកសាររួមរួចហើយតែរក្សាទុកមិនបាន?").messages
        generator = InterviewGenerator(Backend(), review=True, scenario_guidance=True, scenario_routing=True, scenario_completion=True)
        generator(messages)
        self.assertEqual(len(calls), 3)
        self.assertIn("closes and reopens the same file", calls[-1])

    def test_pending_file_approval_gets_a_separate_interim_plan(self):
        question = "បុគ្គលិកត្រូវកែឯកសាររួមមុនប្រជុំ តែម្ចាស់ឯកសារមិនទាន់អនុម័ត។"
        approved = "ម្ចាស់ឯកសាររួមបានផ្តល់សិទ្ធិកែ។ តើសាកល្បងរក្សាទុកយ៉ាងដូចម្តេច?"
        self.assertEqual(route_scenario(question, complete=True)[0], "shared_files")
        self.assertEqual(route_scenario(approved, complete=True, approval_dates=True)[0], "shared_files")
        route, steps = route_scenario(question, complete=True, approval_dates=True)
        self.assertEqual(route, "pending_file_approval")
        self.assertIn("someone who already has authorization", steps)
        self.assertIn("intended employee use their own account", steps)

    def test_pending_file_workflow_keeps_authorization_and_changes_only_the_matching_answer(self):
        class Backend:
            def generate_batch(self, conversations, thinking, max_new_tokens):
                return ["ខ្ញុំនឹងពិនិត្យសំណើ។"] * len(conversations)

        pending = self.assistant.prepare("ម្ចាស់ឯកសារមិនឆ្លើយទេ តែយើងត្រូវកែឯកសាររួមមុនកិច្ចប្រជុំ។").messages
        general = self.assistant.prepare("តើអ្នកចូលចិត្តអ្វីខ្លះក្នុងការងារជាអ្នកវិភាគទិន្នន័យ?").messages
        variant = InterviewGenerator(
            Backend(), review=True, scenario_guidance=True, scenario_routing=True, scenario_completion=True,
            scenario_approval_dates=True, file_workflow=True,
        )
        first, second = variant.generate_batch([pending, general])
        self.assertIn("អ្នកដែលមានសិទ្ធិកែឯកសារនេះរួចហើយ", first)
        self.assertIn("បើកឯកសារដដែលឡើងវិញ", first)
        self.assertEqual(second, "ខ្ញុំនឹងពិនិត្យសំណើ។")

    def test_date_format_revision_keeps_source_and_raw_date_in_khmer_rendering(self):
        calls = []

        class Backend:
            def generate_batch(self, conversations, thinking, max_new_tokens):
                calls.append(conversations[0])
                return ["Draft answer."]

        question = "ឯកសារមួយមានថ្ងៃខែឆ្នាំ 19/06/2026 និង 06/07/2026។ តើបម្លែងយ៉ាងដូចម្តេច?"
        messages = self.assistant.prepare(question).messages
        options = dict(review=True, scenario_guidance=True, scenario_routing=True, scenario_completion=True)
        InterviewGenerator(Backend(), **options)(messages)
        self.assertNotIn("raw date string", calls[-1][0]["content"])
        self.assertEqual(route_scenario(question, complete=True, approval_dates=True)[0], "source_dates")
        InterviewGenerator(Backend(), **options, scenario_approval_dates=True)(messages)
        self.assertIn("does not prove the entire export is consistent", calls[-2][0]["content"])
        self.assertIn("raw date string and the source ID", calls[-1][0]["content"])
        self.assertIn("ISO field blank", calls[-1][0]["content"])


if __name__ == "__main__":
    unittest.main()

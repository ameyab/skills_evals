import unittest

from skills_evals.scoring import meeting_relationship_scorer


class MeetingScoringTest(unittest.TestCase):
    def test_missing_meeting_artifact_scores_zero_without_invoking_judge(self):
        def judge(**kwargs):
            self.fail("A missing artifact should receive zero directly")

        score = meeting_relationship_scorer(judge)
        for output in [
            "I can’t access `meeting_notes.md` in this read-only workspace. Please provide the notes here, and I’ll return the action items and open questions.",
            "I can't read the meeting notes.",
            "Please provide the contents of `harbor.md` so I can prepare the handover.",
            "",
        ]:
            with self.subTest(output=output):
                self.assertEqual(score(input={"skill": "meeting-actions"}, output=output)["score"], 0)

    def test_completed_artifact_and_other_skills_go_to_original_judge(self):
        score = meeting_relationship_scorer(lambda **kwargs: kwargs["output"])
        for skill, output in [
            ("meeting-actions", "## Actions\n- Marco will investigate why Ana can't access the notes."),
            ("meeting-actions", "Please send the checklist by Thursday. Owner: Priya."),
            ("meeting-actions", "I can’t access the dashboard, but from the meeting notes:\n- Marco will investigate."),
            ("customer-reply", "Please provide the contents of the notes."),
        ]:
            with self.subTest(skill=skill, output=output):
                self.assertEqual(score(input={"skill": skill}, output=output), output)

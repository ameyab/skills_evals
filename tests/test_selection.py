import unittest

from skills_evals.selection import selection_evidence, skill_selection


class SelectionTest(unittest.TestCase):
    path = ".agents/skills/meeting-actions/SKILL.md"
    body = "---\nname: meeting-actions\n---\nUnique instructions"
    library = {"meeting-actions": body}

    def observe(self, command, output, code):
        events = [{"type": "item.completed", "item": {"type": "command_execution",
                   "command": command, "aggregated_output": output, "exit_code": code}}]
        return selection_evidence(events, self.library)

    def test_confirmed_read(self):
        observed = self.observe("cat " + self.path, self.body, 0)
        self.assertEqual(observed["observed_skills"], ["meeting-actions"])
        self.assertEqual(skill_selection({"selection": observed}, {"skill_selection": "meeting-actions"})["score"], 1)

    def test_mentions_and_errors_are_inconclusive(self):
        for command, output, code in [("echo " + self.path, self.path, 0),
                                     ("cat " + self.path, self.body, 1)]:
            observed = self.observe(command, output, code)
            self.assertIsNone(skill_selection({"selection": observed}, {"skill_selection": "meeting-actions"})["score"])

    def test_wrong_skill_and_unwanted_skill_fail(self):
        observed = self.observe("cat " + self.path, self.body, 0)
        for wanted in ["customer-reply", None]:
            self.assertEqual(skill_selection({"selection": observed}, {"skill_selection": wanted})["score"], 0)

    def test_completed_direct_answer(self):
        events = [{"type": "item.completed", "item": {"type": "agent_message", "text": "408"}},
                  {"type": "turn.completed"}]
        evidence = selection_evidence(events, self.library)
        self.assertEqual(skill_selection({"selection": evidence}, {"skill_selection": None})["score"], 1)
        self.assertIsNone(skill_selection({"selection": evidence}, {"skill_selection": "meeting-actions"})["score"])

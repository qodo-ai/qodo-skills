"""The skill's description and body tell the agent when to offer a session review."""
import re
import unittest
from pathlib import Path

try:
    import yaml
except ImportError:   # PyYAML is optional here; the character checks below still run
    yaml = None

SKILL = Path(__file__).resolve().parents[3] / 'skills/qodo-agent-session-review/SKILL.md'


def skill_parts():
    text = SKILL.read_text(encoding='utf-8').replace('\r\n', '\n')
    frontmatter = re.match(r'---\n(.*?)\n---\n', text, re.S).group(1)
    description = re.search(r'^description: (.+)$', frontmatter, re.M).group(1).strip()
    offer = re.search(r'\n## When to offer a session review\n(.*?)\n## ', text, re.S).group(1)
    return description, offer, frontmatter


class OfferDescriptionTests(unittest.TestCase):
    def test_when_hosts_pick_a_skill_then_the_description_leads_with_the_offer_moments(self):
        description, _, _ = skill_parts()
        self.assertTrue(description.startswith('Offer this after '), description[:60])
        for wording in ('open a pull request or push a material change to one', 'ask first',
                        'docs-, comment-, formatting- or version-only change', 'fix-up push', 'no PR yet'):
            self.assertIn(wording, description)
        self.assertLessEqual(len(description), 1024, 'hosts cap the description at 1024 characters')
        self.assertLessEqual(len(re.findall(r'[.?!](?:\s|$)', description)), 2, 'a description is one or two sentences')

    def test_when_the_description_is_loaded_as_yaml_then_no_word_is_dropped(self):
        description, _, frontmatter = skill_parts()
        if yaml is None:
            self.skipTest('PyYAML is not installed; the plain-scalar checks below cover the common cases')
        self.assertEqual(yaml.safe_load(frontmatter)['description'], description)

    def test_when_the_description_is_written_then_it_stays_a_plain_scalar(self):
        description, _, _ = skill_parts()
        self.assertNotIn(description[0], '"\'&*!|>%@`#-?:[]{},')   # a plain scalar, kept whole
        self.assertNotIn(' #', description)    # a comment would cut it short
        self.assertNotIn(': ', description)    # a mapping would make it invalid

    def test_when_the_body_is_loaded_then_its_offer_section_names_the_same_moments_and_exclusions(self):
        _, offer, _ = skill_parts()
        for wording in ('You opened a PR', 'You pushed commits to a PR', 'material', 'docs-',
                        'fix-up push', 'no PR yet', 'Never push or open a PR to make an offer'):
            self.assertIn(wording, offer)


if __name__ == '__main__':
    unittest.main()

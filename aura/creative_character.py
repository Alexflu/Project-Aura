"""A playful starting character sheet; practice evidence is tracked separately.

Ability/skill names and the 4d6 method are adapted from SRD 5.2.1, CC-BY-4.0.
See THIRD_PARTY_NOTICES.md. Progression and creative focus rules are Aura's own.
"""
import random

ABILITIES = ("Strength", "Dexterity", "Constitution", "Intelligence", "Wisdom", "Charisma")
SKILLS = {"Strength": ("Athletics",),
          "Dexterity": ("Acrobatics", "Sleight of Hand", "Stealth"),
          "Constitution": (),
          "Intelligence": ("Arcana", "History", "Investigation", "Nature", "Religion"),
          "Wisdom": ("Animal Handling", "Insight", "Medicine", "Perception", "Survival"),
          "Charisma": ("Deception", "Intimidation", "Performance", "Persuasion")}


def roll_attributes(rng=None):
    rng = rng or random.SystemRandom()
    result = []
    for ability in ABILITIES:
        dice = [rng.randint(1, 6) for _ in range(4)]
        score = sum(dice) - min(dice)
        result.append(dict(ability=ability, dice=dice, score=score, modifier=(score - 10) // 2))
    return result

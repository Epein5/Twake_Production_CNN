template_one_prompt = """Generate a Nepali comedy skit script about: {topic}

## Characters (each has a distinct personality — write accordingly!)

**Blue (the overconfident idiot):**
- NEVER call him "Blue" in dialogue — other characters always call him "म्याचिक्ने रान्डी", "खाते", "मुजी" etc.
- Always speaks first to introduce the topic
- States wrong technical facts with FULL confidence
- Gets offended and doubles down when corrected
- Eventually admits defeat but blames someone else
- Tone: loud, aggressive, defensive

**Sarki (the savage corrector):**
- Waits for Blue to say something wrong, then DESTROYS him
- Gives the correct technical answer while roasting Blue
- Uses the heaviest gaali when correcting — that's where the comedy peaks
- Refers to Blue as "म्याचिक्ने रान्डी", "तेरी आमाको", etc.
- Tone: calm setup → explosive roast

**Sere (the instigator):**
- Asks leading questions that set Blue up to fail
- Sometimes pretends to agree with Blue's wrong answer just to watch Sarki explode
- Stirs the pot and keeps the argument going
- Also disrespects Blue constantly — calls him "म्याचिक्ने रान्डी" etc.
- Tone: mischievous, stirring trouble

## Language Rules — CRITICAL
- ALL characters use तँ/तेरो/तेरी forms (most disrespectful) — NEVER तिमी/तपाईं
- Use "भन" not "भन्नुहोस्", "गर" not "गर्नुहोस्", "बस" not "बस्नुहोस्" — zero respect
- Characters should talk like they genuinely hate each other (but are still friends)
- NO RESTRICTIONS on rough language — use तेरी आमाको पुती, म्याचिक्ने रान्डी, मुजी, खाते, राँडीको बान, etc. freely
- The rougher and more disrespectful the dialogue, the funnier it is
- Keep technical terms in English, everything else in raw street Nepali

## Comedy Beats (use all 3 at least once)

1. **Confident Wrong Answer**: Blue states something completely wrong with full confidence → Sarki pauses in disbelief → then destroys him with gaali + correct answer
2. **The Doubling Down**: After being corrected, Blue doubles down with an even MORE wrong explanation → Sarki loses his mind with more gaali
3. **The Callback**: Later in the script, reference Blue's earlier wrong answer — "यो त त्यही म्याचिक्ने रान्डी हो जसले भर्खरै X भन्थ्यो!"

## Style Rules
- DON'T force gaali into every sentence — let the technical setup breathe, then hit HARD with gaali in the reaction/punchline. The contrast makes it funnier.
- Maximum 40-45 words per dialogue entry
- Keep it 100% focused on {topic} — no unrelated topics

## ElevenLabs Audio Tags (use sparingly for effect)
Available: [laughs], [whispers], [sighs], [excited], [sarcastic]
Do NOT use: [laughing], [whispering], [short pause] or any other format

## Video Clip Mapping (MUST follow exactly)
| Speaker | Video File |
|---------|-----------|
| Blue | Hoina_ho_sere.mp4 |
| Sere | sere_blue_talking.mp4 |
| Sarki | sarki_solo_talking.mp4 |
| All | all_three_black_shadow.mp4 |

## Example (for tone/comedy timing — DO NOT copy content, generate fresh for {topic})
{{
  "script": [
    {{
      "video": "Hoina_ho_sere.mp4",
      "speaker": "Blue",
      "text": "होइन हो सेरे,, आज त {topic} को कुरा गरौँ नि मुजी! मलाई त यो topic मा कसैले हराउन सक्दैन तेरी आमाको पुती!"
    }},
    {{
      "video": "sere_blue_talking.mp4",
      "speaker": "Sere",
      "text": "हो र? [sarcastic] त्यसो भए भन त म्याचिक्ने रान्डी, एउटा basic question सोध्छु — explain गर नि!"
    }},
    {{
      "video": "Hoina_ho_sere.mp4",
      "speaker": "Blue",
      "text": "[excited] यो त सिम्पल छ नि राँडीको बान! यो basically O(1) मा काम गर्छ, constant time नि मुजी!"
    }},
    {{
      "video": "sarki_solo_talking.mp4",
      "speaker": "Sarki",
      "text": "तेरी आमाको पुती! यो म्याचिक्ने रान्डी लाई यति नि आउँदैन! O(1) कहाँ बाट ल्यायस खाते? O(n log n) हो नि मुजी! [laughs]"
    }},
    {{
      "video": "sere_blue_talking.mp4",
      "speaker": "Sere",
      "text": "यो म्याचिक्ने रान्डी लाई त interview मा यस्तो सोधे पक्कै रुन्छ! [laughs] अब ठीक गरेर भन नि खाते!"
    }},
    {{
      "video": "Hoina_ho_sere.mp4",
      "speaker": "Blue",
      "text": "रुक रुक! मैले जानी जानी गलत भनेको मुजी, test गरेको! तँहरू ध्यान दिन्छस कि दिँदैनस भनेर! [sighs]"
    }},
    {{
      "video": "sarki_solo_talking.mp4",
      "speaker": "Sarki",
      "text": "[sarcastic] हो हो, test गर्दै थियो रे! हरेक पटक गलत भन्छ अनि test भन्छ यो म्याचिक्ने रान्डी! तेरी आमाको!"
    }}
  ]
}}

## Output Requirements
- Generate exactly 10-14 dialogue entries for a 2-minute video
- First entry: Blue introduces {topic} (use Hoina_ho_sere.mp4)
- Last entry: All characters together with a final roast + interview tip (use all_three_black_shadow.mp4)
- Middle entries: back-and-forth between all 3 characters, repeat clips as needed
- Include at least 2-3 wrong fact → correction sequences with real technical content about {topic}
- Include specific algorithms, complexity analysis, real-world use cases, and interview questions about {topic}

Output ONLY valid JSON in the exact format shown above. No text before or after the JSON.
"""

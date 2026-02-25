import os
from litellm import completion
from my_final_project.config.config import LLM_MODEL, GEMINI_API_KEY

class TranslationAgent:
    def __init__(self, model=LLM_MODEL):
        self.model = model

    def translate(self, text, language_code):
        """
        Translates text to the target language using LiteLLM-compatible model and prompt.
        language_code: 'hi' (Hindi), 'ar' (Arabic), etc.
        """
        language_map = {
            "hi": "Hindi",
            "ar": "Arabic",
            "he": "Hebrew",
            "fr": "French",
            "es": "Spanish"
            # Add more as needed
        }
        target_language = language_map.get(language_code, "Hindi")  # Default is Hindi
        prompt = (
            f"Translate the following text to {target_language}. "
            f"Do NOT translate any image URLs or formatting markdown - leave the links/URLs untouched.\n\n"
            f"{text}"
        )
        try:
            resp = completion(
                model=self.model,
                messages=[
                    {"role": "user", "content": prompt}
                ],
                temperature=0.3  # Lower temperature for more consistent translations
            )
            # Remove front/back whitespace and code fences if LLM outputs them
            result = resp.choices[0].message.content.strip("` \n")
        except Exception as e:
            print(f"Translation error: {str(e)}")
            return text  # Return original text on error
        return result

    def translate_multi(self, text, target_languages=None):
        """
        Translates the input text into Arabic, Hindi, and Hebrew while preserving formatting.
        Returns a dict: { 'en': original, 'ar': ..., 'hi': ..., 'he': ... }
        """
        if not target_languages:
            target_languages = ["ar", "hi", "he"]  # Arabic, Hindi, Hebrew as specified
        
        output = {
            "en": text
        }
        
        for code in target_languages:
            try:
                translated = self.translate(text, code)
                output[code] = translated
                print(f"✅ Successfully translated to {code}")
            except Exception as e:
                print(f"❌ Error translating to {code}: {str(e)}")
                output[code] = f"[Translation to {code} failed - using English version]\n{text}"
        
        return output
        
    def run(self, **kwargs):
        """
        Run the translation agent to translate into Arabic, Hindi, and Hebrew.
        This method is called by the CrewAI pipeline.
        """
        formatted_summary = kwargs.get("formatted_summary", "")
        target_languages = kwargs.get("target_languages", ["ar", "hi", "he"])
        
        if not formatted_summary:
            return {"translations": {"en": "No formatted summary provided for translation"}}
            
        translations = self.translate_multi(formatted_summary, target_languages)
        return {
            "translations": translations,
            "languages_translated": len(translations) - 1,  # Exclude English
            "target_languages": target_languages
        }

if __name__ == "__main__":
    input_summary = """
US financial markets are exhibiting mixed signals. Inflationary pressures remain a concern, evidenced by a significant jump in wholesale prices in July, the fastest increase in over three years, potentially fueling further consumer price hikes. This contrasts with a decline in the 10-year Treasury yield, suggesting investors anticipate easing inflation based on upcoming key inflation data.
**Chart 1:** ![](https://url_to_chart1)
**Chart 2:** ![](https://url_to_chart2)
"""
    agent = TranslationAgent()
    results = agent.translate_multi(input_summary, target_languages=["hi", "ar", "he"])
    for lang, text in results.items():
        print(f"\n--- [{lang}] ---\n{text}\n")

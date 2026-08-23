import os
import json
from google import genai
from openai import OpenAI

class LLMManager:
    def __init__(self):
        self.gemini_client = genai.Client() if os.environ.get("GEMINI_API_KEY") else None
        
        self.groq_key = os.environ.get("GROQ_API_KEY")
        self.groq_client = OpenAI(api_key=self.groq_key, base_url="https://api.groq.com/openai/v1") if self.groq_key else None
        
        self.or_key = os.environ.get("OPENROUTER_API_KEY")
        self.or_client = OpenAI(api_key=self.or_key, base_url="https://openrouter.ai/api/v1") if self.or_key else None

        # Sequence of providers to try if one fails due to rate limits or errors
        self.providers = [
            ("gemini", "gemini-3.5-flash-lite"),
            ("groq", "llama3-8b-8192"), 
            ("openrouter", "google/gemini-flash-1.5")
        ]

    def generate_json(self, prompt, schema_class):
        for provider, model in self.providers:
            try:
                print(f"[*] Trying provider: {provider} with model {model}...")
                if provider == "gemini" and self.gemini_client:
                    chat = self.gemini_client.chats.create(
                        model=model,
                        config={
                            "response_mime_type": "application/json",
                            "response_schema": schema_class,
                            "temperature": 0.1,
                        }
                    )
                    res = chat.send_message(prompt)
                    return json.loads(res.text)
                elif provider in ["groq", "openrouter"]:
                    client = self.groq_client if provider == "groq" else self.or_client
                    if not client:
                        continue
                    
                    schema_str = json.dumps(schema_class.model_json_schema())
                    full_prompt = prompt + f"\n\nYou MUST return a JSON object matching this exact JSON schema:\n{schema_str}"
                    
                    completion = client.chat.completions.create(
                        model=model,
                        messages=[{"role": "user", "content": full_prompt}],
                        temperature=0.1,
                        response_format={"type": "json_object"}
                    )
                    return json.loads(completion.choices[0].message.content)
            except Exception as e:
                print(f"[!] Provider {provider} failed: {e}. Switching to next model...")
                continue
                
        raise Exception("All LLM providers failed or rate limits exceeded. Check your keys.")

    def generate_text(self, prompt, system_instruction):
        for provider, model in self.providers:
            try:
                print(f"[*] Trying provider: {provider} with model {model}...")
                if provider == "gemini" and self.gemini_client:
                    chat = self.gemini_client.chats.create(
                        model=model,
                        config={
                            "system_instruction": system_instruction,
                            "temperature": 0.2,
                        }
                    )
                    return chat.send_message(prompt).text
                elif provider in ["groq", "openrouter"]:
                    client = self.groq_client if provider == "groq" else self.or_client
                    if not client:
                        continue
                    completion = client.chat.completions.create(
                        model=model,
                        messages=[
                            {"role": "system", "content": system_instruction},
                            {"role": "user", "content": prompt}
                        ],
                        temperature=0.2
                    )
                    return completion.choices[0].message.content
            except Exception as e:
                print(f"[!] Provider {provider} failed: {e}. Switching to next model...")
                continue
                
        raise Exception("All LLM providers failed or rate limits exceeded. Check your keys.")

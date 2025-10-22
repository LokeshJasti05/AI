from google import genai
from openai import OpenAI
from mistralai import Mistral
from SFCPL_APIS_dj.env_settings import APIKeys
import base64
from pinecone import Pinecone
import re
import json
class Auth:
    def __init__(self):
        self.__openai_client=OpenAI(api_key=APIKeys.OPENAI)
        self.mistral_api_key=APIKeys.OCR
        self.__mistral_client=Mistral(api_key=self.mistral_api_key)
        self.pc=Pinecone(api_key=APIKeys.PINECONE)
        self.pc_index_name=APIKeys.PINECONE_INDEX_NAME
        #self.gemini_api_key=APIKeys.GEMINI
        # self.__gemini_client = genai.Client(api_key=self.gemini_api_key)

    def get_mistral_client(self):
        return self.__mistral_client

    def get_openai_client(self):
        return self.__openai_client
    
    def get_pinecone_index(self):
        return self.pc.Index(self.pc_index_name)
    
    # def get_gemini_client(self):
    #     return self.__gemini_client
        


class LLM:
    def __init__(self):
        self.auth_obj=Auth()
        #self.gemini_client=self.auth_obj.get_gemini_client()
        self.openai_client=self.auth_obj.get_openai_client()
        self.mistral_client=self.auth_obj.get_mistral_client()
        self.pinecone_index=self.auth_obj.get_pinecone_index()

    def get_openai_response(self,prompt):
        response = self.openai_client.responses.create(
            model="gpt-3.5-turbo",
            input=prompt
        )
        return response.output_text

    def format_prompt(self,replacer,user_input,system_prompt,isPath=False):
        if(isPath==True):
            with open(system_prompt,'r') as f:
                system_prompt=f.read()
        system_prompt=system_prompt.replace(replacer,user_input)
        return system_prompt
    
    def get_openai_response_with_image_url(self,prompt,image_url):
        response = self.openai_client.responses.create(
            model="gpt-4.1",
            input=[
                {
                    "role": "user",
                    "content": [
                        { "type": "input_text", "text": prompt },
                        {
                            "type": "input_image",
                            "image_url": image_url,
                        }
                    ]
                }
            ]
        )
        return response.output_text

    def get_openai_response_with_file_url(self,prompt,file_url):
        response = self.openai_client.responses.create(
            model="gpt-4.1",
            input=[
                {
                    "role": "user",
                    "content": [
                        { "type": "input_text", "text": prompt },
                        {
                            "type": "input_file",
                            "file_url": file_url,
                        }
                    ]
                }
            ]
        )
        return response.output_text

    def get_openai_response_with_image_b64(self,prompt,image_path):
        def encode_image(image_path):
            with open(image_path, "rb") as image_file:
                return base64.b64encode(image_file.read()).decode("utf-8")


        response = self.openai_client.responses.create(
            model="gpt-4.1",
            input=[
                {
                    "role": "user",
                    "content": [
                        { "type": "input_text", "text": prompt },
                        {
                            "type": "input_image",
                            "image_url": f"data:image/jpeg;base64,{encode_image(image_path)}",
                        }
                    ]
                }
            ]
        )
        return response.output_text
    
    def reasoning_response(self, prompt):
        """
        Use OpenAI's o-series reasoning model for complex evaluation tasks (text-only).
        These models are designed for deeper reasoning and analysis but do NOT support images.
        """
        response = self.openai_client.chat.completions.create(
            model="o1-mini",
            messages=[
                {
                    "role": "user",
                    "content": prompt
                }
            ]
        )
        return response.choices[0].message.content

    def format_json(self, raw_string: str):
        """Parse a possibly-fenced JSON string from an LLM into a Python object.

        - Strips Markdown code fences like ```json ... ``` or ``` ... ```
        - Extracts the JSON object/array portion if extra prose surrounds it
        - Returns the parsed Python object (dict/list)
        - Returns error dict if parsing fails
        """
        if not isinstance(raw_string, str):
            return raw_string

        text = raw_string.strip()
        print(">>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>")
        print("TEXT")
        print(text)
        print(">>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>")
        # Handle empty or whitespace-only strings
        if not text:
            import logging
            logger = logging.getLogger(__name__)
            logger.warning("Empty string provided to format_json")
            return {
                "feedback": "No response generated from LLM",
                "status": False
            }

        # If code fences are present, extract content between the first and last fence
        if "```" in text:
            first = text.find("```")
            last = text.rfind("```")
            if first != -1 and last != -1 and last > first:
                inner = text[first + 3:last]
                # Remove an optional language tag on the first line after the opening fence
                inner = re.sub(r"^\s*[a-zA-Z0-9_+-]*\s*\n", "", inner)
                text = inner.strip()

        # Try to isolate a JSON object or array if there is leading/trailing prose
        candidates = []
        first_curly = text.find("{")
        if first_curly != -1:
            last_curly = text.rfind("}")
            if last_curly != -1 and last_curly > first_curly:
                candidates.append(text[first_curly:last_curly + 1])

        first_bracket = text.find("[")
        if first_bracket != -1:
            last_bracket = text.rfind("]")
            if last_bracket != -1 and last_bracket > first_bracket:
                candidates.append(text[first_bracket:last_bracket + 1])

        # Prefer object candidate over array when both exist
        for candidate in candidates:
            try:
                return json.loads(candidate)
            except json.JSONDecodeError:
                pass

        # As a fallback, attempt direct parse after trimming fences
        # Also remove lone fences if they remained
        text = re.sub(r"^```[a-zA-Z]*\s*", "", text)
        text = re.sub(r"\s*```$", "", text)

        # Final attempt to parse
        try:
            return json.loads(text)
        except json.JSONDecodeError as e:
            import logging
            logger = logging.getLogger(__name__)
            logger.error(f"Failed to parse JSON from LLM response. Error: {e}. Text: {text[:200]}")
            # Return a default error response instead of raising
            return {
                "feedback": f"Failed to parse LLM response as JSON: {str(e)}",
                "status": False
            }

    """---------------- GEMINI CODE (if ever needed) ----------------"""

    # def get_gemini_response(self,prompt):
    #     response = self.gemini_client.models.generate_content(
    #         model="gemini-2.5-flash",
    #         contents=prompt
    #     )
    #     return response.text

    # def get_gemini_response_with_image(self, prompt, image_path):
    #     """Send text prompt with image to Gemini"""
        
    #     # Read and encode the image
    #     with open(image_path, "rb") as image_file:
    #         image_data = base64.b64encode(image_file.read()).decode('utf-8')
        
    #     # Create multimodal content
    #     contents = [
    #         {
    #             "role": "user",
    #             "parts": [
    #                 {"text": prompt},
    #                 {
    #                     "inline_data": {
    #                         "mime_type": "image/jpeg",
    #                         "data": image_data
    #                     }
    #                 }
    #             ]
    #         }
    #     ]
        
    #     response = self.gemini_client.models.generate_content(
    #         model="gemini-2.5-flash",
    #         contents=contents
    #     )
    #     return response.text

    """---------------- END GEMINI CODE ----------------"""

from django.core.cache import cache
class UserContextManager:
    
    def __init__(self):
        self.context=[]
        print("ContextManager initialized")


    def format_context(self,cached_context):
        context_str=""
        for i in cached_context:
            context_str+=f"user_query: {i['user_query']}\nagent_response: {i['agent_response']}\n"
        return context_str

    def get_context(self,convo_id):
        cache_key = f"user_context_{convo_id}"
        cached_context = cache.get(cache_key,[])
        return self.format_context(cached_context)

    def add_context(self,user_query,agent_response,convo_id):
        cache_key = f"user_context_{convo_id}"
        cached_context = cache.get(cache_key,[])
        if cached_context:
            cached_context.append({"user_query":user_query,"agent_response":agent_response})
        else:
            cached_context.append({"user_query":user_query,"agent_response":agent_response})
        cache.set(cache_key, cached_context)

class AgentContextManager:
    def __init__(self):
        self.context=[]
        print("AgentContextManager initialized")

    def format_context(self):
        context_str=""
        for i in self.context:
            context_str+=f"rag_query: {i['rag_query']}\nagent_response: {i['agent_response']}\n"
        return context_str
    
    def get_context(self):
        return self.format_context()
    
    def add_context(self,rag_query,agent_response):
        self.context.append({"rag_query":rag_query,"agent_response":agent_response})
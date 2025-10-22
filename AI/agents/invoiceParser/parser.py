from AI.utils import MistralOCR,LLM,S3Client
import os
from django.conf import settings
import re
import json
from concurrent.futures import ThreadPoolExecutor, wait
BASE_DIR=settings.BASE_DIR
from .heuristics import Heuristics
import logging
logger = logging.getLogger(__name__)


"""
------------------------PARSER CLASS : (inherits from ocr_check class)--------------------------------
delegates to either ocr_local or ocr_url based on the file type(s3 presigned url?)
"""

class InvoiceParser(MistralOCR):
    def __init__(self, env_path=None):
        self.llm_obj=LLM()
        self.heuristics=Heuristics()
        self.aws_obj=S3Client()
        client=self.llm_obj.mistral_client
        super().__init__(client)
        self.description={
            "invoice_date":"date of the invoice",
            "vendor_name":"The organization or the supplier from whom a service has been received.",
            "invoice_number":"The unique invoice number of the invoice, which will help us identify the invoice uniquely.",
            "saarathi_gstin":"The GSTIN of Saarathi's branch which has received the service(GSTIN of the shipping address).",
            "branch":"The city of the branch at which Saarathi has received the service(Shipping address)",
            "state":"The state of the branch at which Saarathi has received the service(Shipping address)",
            "pos":"Should be the same as **state** (state of the shipping address)",
            "vendor_gstin":"The GSTIN of the vendor from whom the service has been received(usually located at a position which is not in shipping or billing address).",
            "vendor_state":"The state of the vendor from whom the service has been received(usually located at Vendor address, might or might not be present in the invoice).",
            "vendor_pan":"The PAN of the vendor from whom the service has been received(usually located at a position which is not in shipping or billing address).",
            "gst%":"The GST percentage of the invoice which is applied. Often times, the GST % will be mentioned in the invoice but it will not be taxed. Only extract the total GST % applied on the base amount.",
            "base_amount":"the amount before additional things like cgst, sgst, igst are added",
            "cgst":"cgst will be present in the invoice. 0 if not present.",
            "sgst":"sgst will be present in the invoice. 0 if not present.",
            "igst":"igst will be present in the invoice. 0 if not present.",
            "total":"the total amount of the invoice after all the additional things like cgst, sgst, igst are added. Will be present in the invoice.",
            "name_of_beneficiary":"The name of the beneficiary of the invoice.",
            "beneficiary_bank_account_number":"The bank account number of the beneficiary of the invoice.",
            "beneficiary_bank_name":"The name of the bank of the beneficiary of the invoice.",
            "beneficiary_bank_ifsc_code":"The IFSC code of the bank of the beneficiary of the invoice.",
            "invoice_type":"tells PROFORMA INVOICE on the document otherwise nothing will be mentioned, if nothing is mentioned then it is supposed to be STANDARD INVOICE",
            "summary":"Take a look at the items and their respective prices in the invoice and write a summary for the invoice.",
        }
        
    def parse_invoice(self,path):
        try:
            if ("http" in path):
                ocr_response=self.ocr_url(path)
            elif (path.endswith(".pdf") or path.endswith(".png") or path.endswith(".jpg") or path.endswith(".jpeg")):
                ocr_response=self.ocr_local(path)
            else:
                return "Invalid file type"

            data=self.response_parser(ocr_response)
            #logger.info(data)
            return data
        except Exception as e:
            logger.error(f"Error in parse_invoice: {str(e)}")
            # Return simple error field for frontend display
            error_message = "failed to parse invoice"
            
            # Add specific error details based on exception type
            if "invalid file type" in str(e).lower():
                error_message = "unsupported file format"
            elif "network" in str(e).lower() or "connection" in str(e).lower():
                error_message = "network connection failed"
            
            return f"{{'error': '{error_message}'}}"  # Return as string to match expected return type
    
    def compare_results(self, result1: dict, result2: dict) -> tuple[bool, list[str]]:
        mismatch_fields=[]
        if(len(result1.keys())!=len(result2.keys())):
            mismatch_fields.extend(result1.keys())
            return False, mismatch_fields

        for key in result1.keys():
            if(result1[key] == "null" or result1[key] == "None" or result1[key] == None or result1[key] == ""):
                if(result2[key] != "null" or result2[key] != "None" or result2[key] != None or result2[key] != ""):
                    result1[key]=result2[key]
                else:
                    mismatch_fields.append(key)
            elif(result2[key] == "null" or result2[key] == "None" or result2[key] == None or result2[key] == ""):
                if(result1[key] != "null" or result1[key] != "None" or result1[key] != None or result1[key] != ""):
                    result2[key]=result1[key]
                else:
                    mismatch_fields.append(key)
            elif result1[key] != result2[key]:
                mismatch_fields.append(key)
        if(len(mismatch_fields)>0):
            return False, mismatch_fields
        return True, []

    def generate_json(self,data):
        try:
            ocr_path=os.path.join(BASE_DIR,"AI","agents","invoiceParser","prompts","OCRprompt.md")
            with open(ocr_path, "r") as file:
                prompt = file.read()
            prompt=prompt+"\n"+data
            ans=self.llm_obj.get_openai_response(prompt)
            logger.info(f"finished generating json: \n{ans}")
            parsed_result = self.parseAns(ans)
            logger.info(f"Parsed result: \n{parsed_result}")
            logger.info(f"Parsed result type: {type(parsed_result)}")
            logger.info(f"Parsed result keys: {list(parsed_result.keys()) if isinstance(parsed_result, dict) else 'Not a dict'}")
            return parsed_result
        except Exception as e:
            logger.error(f"Error in generate_json: {str(e)}")
            # Return simple error field for frontend display
            error_message = "failed to generate json"
            
            # Add specific error details based on exception type
            if "context_length_exceeded" in str(e).lower():
                error_message = "file is too big to process"
            elif "rate_limit" in str(e).lower():
                error_message = "too many requests, please try again"
            elif "invalid_request" in str(e).lower():
                error_message = "invalid request format"
            
            return {"error": error_message}

    def generate_beneficiary_json(self,data):
        try:
            beneficiary_path=os.path.join(BASE_DIR,"AI","agents","invoiceParser","prompts","beneficiaryParser.md")
            with open(beneficiary_path, "r") as file:
                prompt = file.read()
            prompt=prompt+"\n"+data
            ans=self.llm_obj.get_openai_response(prompt)
            return self.parseAns(ans)
        except Exception as e:
            logger.error(f"Error in generate_beneficiary_json: {str(e)}")
            return {"error": "failed to generate beneficiary json"}

    def parseAns(self, raw_string: str):
        """Parse a possibly-fenced JSON string from an LLM into a Python object.
        - Strips Markdown code fences like ```json ... ``` or ``` ... ```
        - Extracts the JSON object/array portion if extra prose surrounds it
        - Returns the parsed Python object (dict/list)
        """
        if not isinstance(raw_string, str):
            return raw_string

        text = raw_string.strip()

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

        return json.loads(text)

    def validate_result(self, result):
        """Validate that result contains all required fields."""
        required_fields = [
            "invoice_date", "vendor_name", "invoice_number", "saarathi_gstin", 
            "branch", "state", "pos", "vendor_gstin", "vendor_state", "vendor_pan",
            "gst%", "base_amount", "cgst", "sgst", "igst", "total",
            "name_of_beneficiary", "beneficiary_bank_account_number", 
            "beneficiary_bank_name", "beneficiary_bank_ifsc_code", 
            "invoice_type", "summary"
        ]
        
        missing_fields = []
        for field in required_fields:
            if field not in result:
                missing_fields.append(field)
        
        if missing_fields:
            logger.warning(f"Missing fields in result: {missing_fields}")
            # Add missing fields with null values
            for field in missing_fields:
                result[field] = None
        
        return result

    def run(self, path):
        """
        Run invoice parsing twice in parallel to improve accuracy.
        
        Args:
            path: S3 URL or local file path to the invoice (similar to parse_invoice)
            
        Returns:
            Parsed invoice data
        """
        logger.info(f"Starting parallel invoice parsing for: {path}")
        
        data=self.parse_invoice(path)
        # Run generate_json twice in parallel
        with ThreadPoolExecutor(max_workers=2) as executor:
            future1 = executor.submit(self.generate_json, data)
            future2 = executor.submit(self.generate_json, data)
            beneficiary_future = executor.submit(self.generate_beneficiary_json, data)
            # Wait for BOTH futures to complete before retrieving results
            wait([future1, future2, beneficiary_future])
            
            # Now get results from both parallel executions (both are already done)
            result1 = future1.result()
            result2 = future2.result()
            beneficiary_result = beneficiary_future.result()
        logger.info("Parallel parsing completed")
        logger.info(f"Result 1: {result1}")
        logger.info(f"Result 2: {result2}")
        logger.info(f"Beneficiary result: {beneficiary_result}")
        # Validate results to ensure all fields are present
        result1 = self.validate_result(result1)
        result2 = self.validate_result(result2)
        #beneficiary_result = self.validate_result(beneficiary_result)
        # Compare both results
        are_same, mismatched_fields = self.compare_results(result1, result2)
        
        if are_same:
            logger.info("Both results match! Returning result1")
            result1=self.run_heuristics(path,result1)
            result1["name_of_beneficiary"]=beneficiary_result["name_of_beneficiary"]
            result1["beneficiary_bank_account_number"]=beneficiary_result["beneficiary_bank_account_number"]
            result1["beneficiary_bank_name"]=beneficiary_result["beneficiary_bank_name"]
            result1["beneficiary_bank_ifsc_code"]=beneficiary_result["beneficiary_bank_ifsc_code"]
            return result1
        logger.warning(f"Results don't match! Mismatched fields: {mismatched_fields}")
        logger.info("Going for fallback")
        final_result = self.fallback(path, mismatched_fields, result1, result2)
        final_result["name_of_beneficiary"]=beneficiary_result["name_of_beneficiary"]
        final_result["beneficiary_bank_account_number"]=beneficiary_result["beneficiary_bank_account_number"]
        final_result["beneficiary_bank_name"]=beneficiary_result["beneficiary_bank_name"]
        final_result["beneficiary_bank_ifsc_code"]=beneficiary_result["beneficiary_bank_ifsc_code"]
        return final_result

    
    def checker(self,path,mismatched_fields,result1,result2):
        prompt_path = os.path.join(BASE_DIR, "AI", "agents", "invoiceParser", "prompts", "checker.md")
        with open(prompt_path, "r") as file:
            prompt = file.read()
        field_types = {
            "invoice_date": "string",
            "vendor_name": "string",
            "invoice_number": "string",
            "saarathi_gstin": "string",
            "branch": "string",
            "state": "string",
            "pos": "string",
            "vendor_gstin": "string",
            "vendor_state": "string",
            "vendor_pan": "string",
            "gst%": "number",
            "base_amount": "number",
            "cgst": "number",
            "sgst": "number",
            "igst": "number",
            "total": "number",
            "name_of_beneficiary": "string",
            "beneficiary_bank_account_number": "string",
            "beneficiary_bank_name": "string",
            "beneficiary_bank_ifsc_code": "string",
            "invoice_type": "string",
            "summary": "string"
        }
        output_format = "{\n"
        for field in mismatched_fields:
            field_type = field_types.get(field, "string")
            output_format += f'    "{field}": {field_type}'
            if field != mismatched_fields[-1]:
                output_format += ","
            output_format += "\n"
        output_format += "}"
        logger.info(f"Output format: \n{output_format}")
        # Build mismatched fields comparison string
        mismatched_values = []
        for field in mismatched_fields:
            val1 = str(result1.get(field, "null"))
            val2 = str(result2.get(field, "null"))
            mismatched_values.append(f"{field} - {val1} or {val2}")
        mismatched_fields_str = "\n".join(mismatched_values)
        logger.info(f"Mismatched fields string: \n{mismatched_fields_str}")
        # Format the prompt with our prepared strings
        prompt = prompt.replace("{replace_with_output_format}", output_format)
        prompt = prompt.replace("{replace_with_mismatched_fields}", mismatched_fields_str)
        logger.info("calling checker")
        ans=self.llm_obj.get_openai_response_with_file_url(prompt,path)
        final_result=self.parseAns(ans)
        for key in final_result.keys():
            result1[key]=final_result[key]
        logger.info(f"Result after checker: \n{result1}")
        return result1

    def fallback(self,path,mismatched_fields,result1,result2):
        critical_fields=["invoice_date","vendor_name","invoice_number","saarathi_gstin","branch","vendor_gstin","vendor_pan","base_amount","cgst","sgst","igst","name_of_beneficiary","beneficiary_bank_account_number","beneficiary_bank_name","beneficiary_bank_ifsc_code","invoice_type"]
        critical_mismatch=[]
        for i in mismatched_fields:
            if i in critical_fields:
                critical_mismatch.append(i)
        logger.info(f"Critical mismatched fields: \n{critical_mismatch}")
        
        # Only call checker if there are critical mismatches
        if critical_mismatch:
            result1=self.checker(path,critical_mismatch,result1,result2)
            logger.info(f"Result after checker: \n{result1}")
        
        logger.info("Running heuristics")
        ans=self.run_heuristics(path,result1)
        return ans

        

    def run_heuristics(self,path,result):
        saarthi_gstin=result["saarathi_gstin"]
        vendor_gstin=result["vendor_gstin"]
        heuristic_result=result.copy()
        # Handle Saarathi GSTIN
        if saarthi_gstin and saarthi_gstin not in ["null", "None", "", None]:
            pos=self.heuristics.get_POS(saarthi_gstin)
            state=self.heuristics.get_state(saarthi_gstin)
        else:
            logger.info("Saarathi GSTIN is null")
            state=result["state"]
            pos=result["pos"]
        
        # Handle Vendor GSTIN
        if vendor_gstin and vendor_gstin not in ["null", "None", "", None]:
            vendor_state=self.heuristics.get_state(vendor_gstin)
            vendor_pan=self.heuristics.get_pan(vendor_gstin)
        else:
            logger.info("Vendor GSTIN is null")
            vendor_state=result["vendor_state"]
            vendor_pan=result["vendor_pan"]
        # Calculate GST and total
        gst=self.heuristics.get_gst(result["cgst"], result["sgst"], result["igst"], result["base_amount"])
        total=self.heuristics.get_total(result["base_amount"], result["cgst"], result["sgst"], result["igst"])
        heuristic_result["state"]=state
        heuristic_result["pos"]=pos
        heuristic_result["vendor_state"]=vendor_state
        heuristic_result["vendor_pan"]=vendor_pan
        heuristic_result["gst%"]=gst
        heuristic_result["total"]=total
        logger.info(f"Heuristic result: \n{heuristic_result}")
        logger.info("comparing original and heuristic result")
        are_same, mismatched_fields = self.compare_results(result,heuristic_result)
        if(are_same):
            logger.info("Original and heuristic result are same")
            return result
        else:
            logger.info("Original and heuristic result are different")
            logger.info(f"Mismatched fields: \n{mismatched_fields}")
            logger.info("Replacing all fields in original with heuristic result")
            return heuristic_result
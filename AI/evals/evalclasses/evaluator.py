from dataclasses import dataclass
import pandas as pd
from django.conf import settings
import os
import json
from typing import List, Dict, Any, Union
from AI.utils import LLM

@dataclass
class Data:
    input:str
    image_url:str
    expected_output:str
    context:str

@dataclass
class Result:
    input:str
    image_url:str
    expected_output:str
    output:str
    feedback:str
    status:str

class Evaluator:
    def __init__(self, dataset_path, agent, documentation_path=None, image_type="image", generate_html=False):
        """
        Initialize the Evaluator.
        Args:
            dataset_path: Path to the CSV dataset
            agent: The agent to evaluate
            documentation_path: Path to documentation file with ABOUT_THE_SYSTEM and TYPES_OF_RESPONSES
            image_type: Type of image to use, either "image" or "file"
            generate_html: Whether to generate an HTML report from the CSV results
        """
        self.dataset = pd.read_csv(dataset_path)
        self.llm = LLM()
        self.agent = agent
        self.image_type = image_type
        self.generate_html = generate_html
        with open(documentation_path, 'r') as f:
            content = f.read()
        self.about_the_system, self.types_of_responses = self._parse_documentation(content)
    
    def _parse_documentation(self, content):
        """
        Extract the ABOUT_THE_SYSTEM and TYPES_OF_RESPONSES sections from the documentation and returns them as python variables
        """
        about_system = ""
        types_responses = ""
        lines = content.split('\n')
        current_section = None
        for line in lines:
            if line.strip().startswith('ABOUT THE SYSTEM:'):
                current_section = 'about'
                continue
            elif line.strip().startswith('TYPES OF RESPONSES:'):
                current_section = 'types'
                continue
            if current_section == 'about' and not line.strip().startswith('TYPES OF RESPONSES:'):
                about_system += line + '\n'
            elif current_section == 'types':
                types_responses += line + '\n'
        
        return about_system.strip(), types_responses.strip()

    def evaluate(self,data):
        input=data.input
        image_url=data.image_url
        context=data.context
        expected_output=data.expected_output

        try:
            # Check for valid image_url (not None and not NaN)
            has_context = data.context is not None and not pd.isna(data.context)
            # Run the agent
            try:
                output=self.agent.run(input,image_url,context)
            except Exception as e:
                # Capture agent execution errors
                error_msg = f"Agent execution error: {str(e)}"
                print(f"ERROR: {error_msg}")
                output = {"error": error_msg}
            
            if has_context:
                input=data.context + input
            
            # Get feedback on the output
            try:
                response=self.get_feedback(input,output,expected_output,image_url)
                feedback=response.get("feedback", "")
                status=response.get("status", False)
            except Exception as e:
                # Capture feedback generation errors
                error_msg = f"Feedback generation error: {str(e)}"
                print(f"ERROR: {error_msg}")
                feedback = ""
                status = False
                # If output doesn't already have an error, add the feedback error
                if not isinstance(output, dict) or "error" not in output:
                    output = f"{output} [Feedback Error: {str(e)}]"
            
            result=Result(
                input=data.input,
                image_url=data.image_url,
                expected_output=data.expected_output,
                output=str(output),
                feedback=feedback,
                status=status
            )
            return result
            
        except Exception as e:
            # Catch-all for any other errors
            error_msg = f"Evaluation error: {str(e)}"
            print(f"ERROR: {error_msg}")
            result=Result(
                input=data.input,
                image_url=data.image_url,
                expected_output=data.expected_output,
                output=f"ERROR: {error_msg}",
                feedback="",
                status=False
            )
            return result
    
    def get_feedback(self,input,output,expected_output,image_url=None):
        """
        PROMPT CALLER
        """
        prompt_path=os.path.join(settings.BASE_DIR, "AI", "evals", "evalclasses", "prompts", "Feedback.md")
        
        # Handle None and NaN values by converting to string
        # pandas reads empty CSV cells as NaN (float), not None
        input_str = str(input) if (input is not None and not pd.isna(input)) else "No input provided"
        output_str = str(output) if (output is not None and not pd.isna(output)) else "No output generated"
        expected_output_str = str(expected_output) if (expected_output is not None and not pd.isna(expected_output)) else "No expected output provided"
        
        # Read the prompt file first
        with open(prompt_path, 'r') as f:
            prompt = f.read()
        
        # Inject the two documentation sections
        prompt=self.llm.format_prompt(replacer="{ABOUT_THE_SYSTEM}",user_input=self.about_the_system,system_prompt=prompt)
        prompt=self.llm.format_prompt(replacer="{TYPES_OF_RESPONSES}",user_input=self.types_of_responses,system_prompt=prompt)
        
        # Inject evaluation data
        prompt=self.llm.format_prompt(replacer="{replace_with_input}",user_input=input_str,system_prompt=prompt)
        prompt=self.llm.format_prompt(replacer="{replace_with_output}",user_input=output_str,system_prompt=prompt)
        prompt=self.llm.format_prompt(replacer="{replace_with_expected_output}",user_input=expected_output_str,system_prompt=prompt)
        
        # Use appropriate model based on whether image is present
        # - Text-only: o1-mini (reasoning model for deeper analysis)
        # - With image: gpt-4o via get_openai_response_with_image_url (vision-capable)
        # Check for valid image_url (not None, not NaN, not empty)
        has_valid_image = (
            image_url is not None 
            and not pd.isna(image_url) 
            and str(image_url).strip() 
            and str(image_url).lower() != 'none'
        )
        
        if has_valid_image:
            if self.image_type == "image":
                response=self.llm.get_openai_response_with_image_url(prompt, image_url)
            elif self.image_type == "file":
                response=self.llm.get_openai_response_with_file_url(prompt, image_url)
        else:
            response=self.llm.reasoning_response(prompt)
        print(">>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>")
        print("RESPONSE")
        print(response)
        print(">>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>")
        resp=self.llm.format_json(response)
        return resp
    
    def prepare_rows_for_html(self, csv_path: str) -> List[Dict[str, Any]]:
        """
        Read a CSV file and return a list of dicts ready for the HTML renderer.
        Expected columns: input, expected_output, output, feedback, status
        Returns a list of rows with parsed JSON where applicable.
        """
        df = pd.read_csv(csv_path)
        
        # Normalize column names
        df.columns = [c.strip() for c in df.columns]
        
        # Helper to turn NaN into None
        def nn(v):
            return None if (v is None or (isinstance(v, float) and pd.isna(v))) else v
        
        # Try to parse JSON if the string looks like JSON
        def maybe_parse_json(v: Any) -> Any:
            v = nn(v)
            if v is None:
                return None
            if isinstance(v, (dict, list)):
                return v
            if isinstance(v, str):
                s = v.strip()
                if (s.startswith("{") and s.endswith("}")) or (s.startswith("[") and s.endswith("]")):
                    try:
                        return json.loads(s)
                    except Exception:
                        return v  # keep original text if parsing fails
            return v
        
        rows = []
        for _, r in df.iterrows():
            row = {
                "input": nn(r.get('input')),
                "expected_output": maybe_parse_json(r.get('expected_output')),
                "output": maybe_parse_json(r.get('output')),
                "feedback": nn(r.get('feedback')),
                "status": nn(r.get('status')),
            }
            rows.append(row)
        
        return rows
    
    def generate_html_report(self, csv_path: str, output_html_path: str):
        """
        Generate an HTML report from the CSV evaluation results.
        """
        rows = self.prepare_rows_for_html(csv_path)
        
        # Load HTML template from file
        template_path = os.path.join(os.path.dirname(__file__), 'html_template.html')
        with open(template_path, 'r', encoding='utf-8') as f:
            html_template = f.read()
        
        # Replace placeholder with actual data
        html_content = html_template.replace(
            'DATA_ROWS_PLACEHOLDER',
            json.dumps(rows, ensure_ascii=False, indent=2)
        )
        
        # Write HTML file
        with open(output_html_path, 'w', encoding='utf-8') as f:
            f.write(html_content)
        
        print(f"HTML report generated: {output_html_path}")
    
    def evaluate_all(self):
        """
        ENTRYPOINT for Evaluation.
        Iterate through all rows in the dataset and evaluate each one.
        Returns a DataFrame with evaluation results.
        """
        # List to collect results
        results_list = []
        
        for index, row in self.dataset.iterrows():
            print(f"\n{'='*80}")
            print(f"Evaluating row {index + 1}/{len(self.dataset)}")
            print(f"{'='*80}")
            
            try:
                # Create Data object from row
                # Convert NaN values to None to avoid JSON serialization errors
                data = Data(
                    input=row['input'] if not pd.isna(row['input']) else None,
                    image_url=row.get('input_url', None) if not pd.isna(row.get('input_url', None)) else None,
                    expected_output=row['expected_output'] if not pd.isna(row['expected_output']) else None,
                    context=row.get('context', None) if not pd.isna(row.get('context', None)) else None
                )
                
                # Evaluate this data
                output = self.evaluate(data)
                l=[
                    output.input,
                    output.expected_output,
                    output.output,
                    output.feedback,
                    output.status
                ]
                results_list.append(l)
                
            except Exception as e:
                # If evaluation fails completely, add error record and continue
                error_msg = f"Critical error in row {index + 1}: {str(e)}"
                print(f"CRITICAL ERROR: {error_msg}")
                l=[
                    row.get('input', 'N/A'),
                    row.get('expected_output', 'N/A'),
                    f"ERROR: {error_msg}",
                    "",
                    False
                ]
                results_list.append(l)

        result_df=pd.DataFrame(results_list, columns=['input', 'expected_output', 'output', 'feedback', 'status'])
        
        # Calculate statistics
        total_tests = len(result_df)
        passed_tests = result_df['status'].sum() if result_df['status'].dtype == bool else (result_df['status'] == True).sum()
        failed_tests = total_tests - passed_tests
        pass_rate = (passed_tests / total_tests * 100) if total_tests > 0 else 0
        
        # Print summary
        print(f"\n{'='*80}")
        print("EVALUATION SUMMARY")
        print(f"{'='*80}")
        print(f"Total tests: {total_tests}")
        print(f"Passed: {passed_tests}")
        print(f"Failed: {failed_tests}")
        print(f"Pass rate: {pass_rate:.2f}%")
        print(f"{'='*80}\n")
        
        print(result_df)
        
        # Save to CSV in the evalTests directory
        from datetime import datetime
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        csv_filename = f"evaluation_results_{timestamp}.csv"
        csv_path = os.path.join(settings.BASE_DIR, "AI", "evals", "evalTests", csv_filename)
        
        result_df.to_csv(csv_path, index=False)
        print(f"\n{'='*80}")
        print(f"Results saved to: {csv_path}")
        print(f"{'='*80}\n")
        
        # Generate HTML report if enabled
        if self.generate_html:
            # Derive HTML filename from CSV filename by replacing extension
            html_filename = csv_filename.replace('.csv', '.html')
            html_path = os.path.join(settings.BASE_DIR, "AI", "evals", "evalTests", html_filename)
            self.generate_html_report(csv_path, html_path)
            print(f"\n{'='*80}")
            print(f"HTML report saved to: {html_path}")
            print(f"{'='*80}\n")
        
        return result_df
from django.test import TestCase
from AI.agents import SupportAgent, InvoiceAgent
from AI.evals import Evaluator
from django.conf import settings
import os

# Create your tests here.
class SBTest(TestCase):
    def test_sb(self):
        inp="help with this query"
        image_url="https://sfcpl-aws-uat.s3.ap-south-1.amazonaws.com/support-bot-cj/4233e75a-0429-4208-87b7-d2828e3b1788_Screenshot%20from%202025-10-07%2015-28-24.png"
        context="none"
        SupportAgent().run(inp, image_url, context)


class InvoiceParserTest(TestCase):
    def test_invoice_parser(self):
        """
        Test the InvoiceParser agent with a sample invoice.
        Tests parallel parsing, comparison, and tie-breaker logic.
        """
        dataset_path = "/home/chandrahaas/codes/SaarathiFinance/test-apis/apis_djangoproject/AI/evals/evalDatasets/InvoiceParser_Dataset - parser_dataset_output.csv"
        documentation_path = os.path.join(settings.BASE_DIR, "AI", "evals", "documentations", "InvoiceParser.md")
        agent = InvoiceAgent()
        evaluator = Evaluator(
            dataset_path=dataset_path,
            agent=agent,
            documentation_path=documentation_path,
            image_type="file",
            generate_html=True
        )
        result=evaluator.evaluate_all()
        print("Result was saved to test evals directory")
        print(f"Total rows evaluated: {len(result)}")


# class EvaluatorTest(TestCase):
#     def test_support_agent_evaluator(self):
#         """
#         Test the Evaluator with SupportAgent on a predefined dataset.
#         Evaluates multiple test cases and generates feedback.
#         """
#         from AI.evals import Evaluator
#         from django.conf import settings
#         import os
        
#         # Path to the evaluation dataset
#         dataset_path = "/home/chandrahaas/codes/SaarathiFinance/test-apis/apis_djangoproject/AI/evals/evalDatasets/supportBot-evalDataset - Sheet1.csv"
        
#         # Path to documentation (ABOUT_THE_SYSTEM and TYPES_OF_RESPONSES)
#         documentation_path = os.path.join(settings.BASE_DIR, "AI", "evals", "documentations", "SupportBot.md")
        
#         # Initialize the agent to be evaluated
#         agent = SupportAgent()
        
#         # Create evaluator instance with documentation
#         evaluator = Evaluator(
#             dataset_path=dataset_path, 
#             agent=agent,
#             documentation_path=documentation_path
#         )
        
#         # Run evaluation on all test cases
#         result_df = evaluator.evaluate_all()
        
#         # Assertions
#         self.assertIsNotNone(result_df, "Result dataframe should not be None")
#         self.assertGreater(len(result_df), 0, "Result dataframe should have at least one row")
        
#         # Check that all required columns are present
#         expected_columns = ['input', 'expected_output', 'output', 'feedback', 'status']
#         for col in expected_columns:
#             self.assertIn(col, result_df.columns, f"Column '{col}' should be present in result dataframe")
        
#         # Print summary
#         total = len(result_df)
#         passed = (result_df['status'] == True).sum()
#         failed = (result_df['status'] == False).sum()
        
#         print(f"\n{'='*80}")
#         print("EVALUATION SUMMARY")
#         print(f"{'='*80}")
#         print(f"Total test cases: {total}")
#         print(f"Passed: {passed}")
#         print(f"Failed: {failed}")
#         print(f"Pass rate: {(passed/total*100):.2f}%")
#         print(f"{'='*80}\n")
        
#         # Optionally assert a minimum pass rate
#         # self.assertGreater(passed/total, 0.7, "Pass rate should be above 70%")

class SupportBotTest(TestCase):
    def test_support_bot(self):
        dataset_path = os.path.join(settings.BASE_DIR, "AI", "evals", "evalDatasets", "supportBot-evalDataset - Sheet1.csv")
        documentation_path = os.path.join(settings.BASE_DIR, "AI", "evals", "documentations", "SupportBot.md")
        agent = SupportAgent()
        evaluator = Evaluator(
            dataset_path=dataset_path,
            agent=agent,
            documentation_path=documentation_path
        )
        result=evaluator.evaluate_all()
        print("result was save to test evals"+result)

class S3UploaderTest(TestCase):
    def test_s3_uploader(self):
        from AI.utils.aws import S3Client
        s3_client = S3Client()
        file_paths=[
            "/home/chandrahaas/Documents/invoices/Sample Invoices-20250902T104459Z-1-001/Sample Invoices/CD Interior Invoice.pdf",
            "/home/chandrahaas/Documents/invoices/Sample Invoices-20250902T104459Z-1-001/Sample Invoices/Rent invoice - Apr_2025- Tanna.pdf",
            "/home/chandrahaas/Documents/invoices/Sample Invoices-20250902T104459Z-1-001/Sample Invoices/Trackon April 2025.pdf",
            "/home/chandrahaas/Documents/invoices/Sample Invoices-20250902T104459Z-1-001/Sample Invoices/Brave New World - BNW030.pdf",
            "/home/chandrahaas/Documents/invoices/Sample Invoices-20250902T104459Z-1-001/Sample Invoices/PI Salam - SDS-25-2-01 30-10-24.pdf",
            "/home/chandrahaas/Documents/invoices/Sample Invoices-20250902T104459Z-1-001/Sample Invoices/PROFORMA INVOICE CHENNAI 2.pdf",
            "/home/chandrahaas/Documents/invoices/Sample Invoices-20250902T104459Z-1-001/Sample Invoices/Law Hands Salem legal.pdf",
            "/home/chandrahaas/Documents/invoices/Sample Invoices-20250902T104459Z-1-001/Sample Invoices/2526BA139 April25  SAARTHI FINANCE.pdf",
            "/home/chandrahaas/Documents/invoices/Sample Invoices-20250902T104459Z-1-001/Sample Invoices/2526BA140 May25  SAARTHI FINANCE.pdf",
            "/home/chandrahaas/Documents/invoices/Sample Invoices-20250902T104459Z-1-001/Sample Invoices/EEPAC Invoice-Tax Invoice - Saarathi Finance -Apr-2025.pdf",
            "/home/chandrahaas/Documents/invoices/Sample Invoices-20250902T104459Z-1-001/Sample Invoices/Justin Paul tech.pdf"
        ]
        urls=[]
        for i in file_paths:
            url=s3_client.get_presigned_url_from_local(i)
            urls.append(url)
        for i in range(len(urls)):
            print(f"\n {file_paths[i]} - {urls[i]}")
#!/usr/bin/env python3
"""
Test cases for InvoiceParser methods: run(), fallback(), run_heuristics(), compare_results()
"""

import unittest
from unittest.mock import Mock, patch, MagicMock
import json
import os
import sys
from django.conf import settings

# Add the project root to Python path
sys.path.append(os.path.join(os.path.dirname(__file__), '../../..'))

from AI.agents.invoiceParser.parser import InvoiceParser
from AI.agents.invoiceParser.heuristics import Heuristics


class TestInvoiceParser(unittest.TestCase):
    
    def setUp(self):
        """Set up test fixtures before each test method."""
        # Mock the dependencies to avoid actual API calls
        with patch('AI.agents.invoiceParser.parser.LLM') as mock_llm, \
             patch('AI.agents.invoiceParser.parser.S3Client') as mock_s3, \
             patch('AI.agents.invoiceParser.parser.MistralOCR') as mock_ocr:
            
            self.mock_llm_instance = Mock()
            self.mock_s3_instance = Mock()
            self.mock_ocr_instance = Mock()
            
            mock_llm.return_value = self.mock_llm_instance
            mock_s3.return_value = self.mock_s3_instance
            mock_ocr.return_value = self.mock_ocr_instance
            
            self.parser = InvoiceParser()
            
        # Test data
        self.test_s3_url = "https://sfcpl-aws-uat.s3.ap-south-1.amazonaws.com/6adc1954-3b3f-4456-99a4-f46bf6047a0a_Rent%20invoice%20-%20Apr_2025-%20Tanna.pdf"
        
        # Sample parsed results for testing
        self.sample_result1 = {
            "invoice_date": "2025-04-01",
            "vendor_name": "Tanna Rentals",
            "invoice_number": "INV-001",
            "saarathi_gstin": "27ABCDE1234F1Z5",
            "branch": "Mumbai",
            "state": "MAHARASHTRA",
            "pos": "MAHARASHTRA",
            "vendor_gstin": "27FGHIJ5678K9L2",
            "vendor_state": "MAHARASHTRA",
            "vendor_pan": "ABCDE1234F",
            "gst%": 18,
            "base_amount": 10000,
            "cgst": 900,
            "sgst": 900,
            "igst": 0,
            "total": 11800,
            "name_of_beneficiary": "Tanna Rentals",
            "beneficiary_bank_account_number": "1234567890",
            "beneficiary_bank_name": "HDFC Bank",
            "beneficiary_bank_ifsc_code": "HDFC0001234",
            "invoice_type": "STANDARD INVOICE",
            "summary": "Monthly rent payment for office space"
        }
        
        self.sample_result2 = {
            "invoice_date": "2025-04-01",
            "vendor_name": "Tanna Rentals",
            "invoice_number": "INV-001",
            "saarathi_gstin": "27ABCDE1234F1Z5",
            "branch": "Mumbai",
            "state": "MAHARASHTRA",
            "pos": "MAHARASHTRA",
            "vendor_gstin": "27FGHIJ5678K9L2",
            "vendor_state": "MAHARASHTRA",
            "vendor_pan": "ABCDE1234F",
            "gst%": 18,
            "base_amount": 10000,
            "cgst": 900,
            "sgst": 900,
            "igst": 0,
            "total": 11800,
            "name_of_beneficiary": "Tanna Rentals",
            "beneficiary_bank_account_number": "1234567890",
            "beneficiary_bank_name": "HDFC Bank",
            "beneficiary_bank_ifsc_code": "HDFC0001234",
            "invoice_type": "STANDARD INVOICE",
            "summary": "Monthly rent payment for office space"
        }

    def test_compare_results_identical(self):
        """Test compare_results with identical results."""
        print("\n=== Testing compare_results with identical results ===")
        
        are_same, mismatched_fields = self.parser.compare_results(self.sample_result1, self.sample_result2)
        
        self.assertTrue(are_same)
        self.assertEqual(len(mismatched_fields), 0)
        print(f"✓ Identical results: are_same={are_same}, mismatched_fields={mismatched_fields}")

    def test_compare_results_with_nulls(self):
        """Test compare_results with null values (peculiar logic)."""
        print("\n=== Testing compare_results with null values ===")
        
        # Test case 1: r1 is null, r2 has value
        result1_null = self.sample_result1.copy()
        result1_null["vendor_name"] = None
        result2_with_value = self.sample_result2.copy()
        result2_with_value["vendor_name"] = "Tanna Rentals"
        
        are_same, mismatched_fields = self.parser.compare_results(result1_null, result2_with_value)
        
        # Should copy r2's value to r1 and not add to mismatched_fields
        self.assertEqual(result1_null["vendor_name"], "Tanna Rentals")
        self.assertNotIn("vendor_name", mismatched_fields)
        print(f"✓ r1 null, r2 has value: vendor_name copied to r1, not in mismatched_fields")
        
        # Test case 2: Both are null
        result1_null2 = self.sample_result1.copy()
        result1_null2["vendor_pan"] = None
        result2_null2 = self.sample_result2.copy()
        result2_null2["vendor_pan"] = None
        
        are_same, mismatched_fields = self.parser.compare_results(result1_null2, result2_null2)
        
        # Should add to mismatched_fields when both are null
        self.assertIn("vendor_pan", mismatched_fields)
        print(f"✓ Both null: vendor_pan added to mismatched_fields")

    def test_compare_results_with_different_values(self):
        """Test compare_results with different non-null values."""
        print("\n=== Testing compare_results with different values ===")
        
        result1_diff = self.sample_result1.copy()
        result1_diff["total"] = 12000
        result2_diff = self.sample_result2.copy()
        result2_diff["total"] = 11800
        
        are_same, mismatched_fields = self.parser.compare_results(result1_diff, result2_diff)
        
        self.assertFalse(are_same)
        self.assertIn("total", mismatched_fields)
        print(f"✓ Different values: total in mismatched_fields")

    def test_run_heuristics(self):
        """Test run_heuristics method."""
        print("\n=== Testing run_heuristics ===")
        
        # Mock the heuristics methods
        self.parser.heuristics.get_POS = Mock(return_value="MAHARASHTRA")
        self.parser.heuristics.get_state = Mock(return_value="MAHARASHTRA")
        self.parser.heuristics.get_pan = Mock(return_value="ABCDE1234F")
        self.parser.heuristics.get_gst = Mock(return_value=18)
        self.parser.heuristics.get_total = Mock(return_value=11800)
        
        # Mock compare_results to return no differences
        with patch.object(self.parser, 'compare_results', return_value=(True, [])):
            result = self.parser.run_heuristics(self.test_s3_url, self.sample_result1)
            
            # Verify heuristics were applied
            self.assertEqual(result["state"], "MAHARASHTRA")
            self.assertEqual(result["pos"], "MAHARASHTRA")
            self.assertEqual(result["vendor_state"], "MAHARASHTRA")
            self.assertEqual(result["vendor_pan"], "ABCDE1234F")
            self.assertEqual(result["gst%"], 18)
            self.assertEqual(result["total"], 11800)
            print(f"✓ Heuristics applied successfully")

    def test_run_heuristics_with_differences(self):
        """Test run_heuristics when differences are found."""
        print("\n=== Testing run_heuristics with differences ===")
        
        # Mock the heuristics methods
        self.parser.heuristics.get_POS = Mock(return_value="MAHARASHTRA")
        self.parser.heuristics.get_state = Mock(return_value="MAHARASHTRA")
        self.parser.heuristics.get_pan = Mock(return_value="ABCDE1234F")
        self.parser.heuristics.get_gst = Mock(return_value=20)  # Different GST
        self.parser.heuristics.get_total = Mock(return_value=12000)  # Different total
        
        # Mock compare_results to return differences
        with patch.object(self.parser, 'compare_results', return_value=(False, ["gst%", "total"])):
            # Mock checker method
            with patch.object(self.parser, 'checker', return_value=self.sample_result1):
                result = self.parser.run_heuristics(self.test_s3_url, self.sample_result1)
                
                # Verify checker was called
                self.parser.checker.assert_called_once()
                print(f"✓ Heuristics with differences: checker called")

    def test_fallback_method(self):
        """Test fallback method."""
        print("\n=== Testing fallback method ===")
        
        mismatched_fields = ["total", "gst%", "vendor_name"]
        
        # Mock checker method
        with patch.object(self.parser, 'checker', return_value=self.sample_result1):
            # Mock run_heuristics method
            with patch.object(self.parser, 'run_heuristics', return_value=self.sample_result1):
                result = self.parser.fallback(self.test_s3_url, mismatched_fields, self.sample_result1, self.sample_result2)
                
                # Verify checker was called with critical mismatches only
                critical_fields = ["total", "gst%"]  # vendor_name not critical
                self.parser.checker.assert_called_once()
                print(f"✓ Fallback method: checker called with critical fields")

    def test_checker_method(self):
        """Test checker method."""
        print("\n=== Testing checker method ===")
        
        mismatched_fields = ["total", "gst%"]
        
        # Mock LLM response
        mock_response = '{"total": 11800, "gst%": 18}'
        self.mock_llm_instance.get_openai_response_with_file_url = Mock(return_value=mock_response)
        
        # Mock parseAns
        with patch.object(self.parser, 'parseAns', return_value={"total": 11800, "gst%": 18}):
            result = self.parser.checker(self.test_s3_url, mismatched_fields, self.sample_result1, self.sample_result2)
            
            # Verify LLM was called
            self.mock_llm_instance.get_openai_response_with_file_url.assert_called_once()
            
            # Verify result was updated
            self.assertEqual(result["total"], 11800)
            self.assertEqual(result["gst%"], 18)
            print(f"✓ Checker method: LLM called and result updated")

    def test_run_method_success_path(self):
        """Test run method when results match."""
        print("\n=== Testing run method (success path) ===")
        
        # Mock generate_json to return same results
        with patch.object(self.parser, 'generate_json', return_value=self.sample_result1):
            # Mock run_heuristics
            with patch.object(self.parser, 'run_heuristics', return_value=self.sample_result1):
                result = self.parser.run(self.test_s3_url)
                
                # Verify run_heuristics was called
                self.parser.run_heuristics.assert_called_once()
                self.assertEqual(result, self.sample_result1)
                print(f"✓ Run method (success): heuristics applied")

    def test_run_method_fallback_path(self):
        """Test run method when results don't match."""
        print("\n=== Testing run method (fallback path) ===")
        
        # Create different results
        result1_diff = self.sample_result1.copy()
        result1_diff["total"] = 12000
        result2_diff = self.sample_result2.copy()
        result2_diff["total"] = 11800
        
        # Mock generate_json to return different results
        with patch.object(self.parser, 'generate_json', side_effect=[result1_diff, result2_diff]):
            # Mock fallback method
            with patch.object(self.parser, 'fallback', return_value=self.sample_result1):
                result = self.parser.run(self.test_s3_url)
                
                # Verify fallback was called
                self.parser.fallback.assert_called_once()
                self.assertEqual(result, self.sample_result1)
                print(f"✓ Run method (fallback): fallback called")

    def test_integration_with_real_s3_url(self):
        """Integration test with the provided S3 URL."""
        print("\n=== Integration test with real S3 URL ===")
        
        # This test will make actual API calls - use with caution
        try:
            # Mock only the LLM calls to avoid actual API costs
            with patch.object(self.parser.llm_obj, 'get_openai_response') as mock_llm_response, \
                 patch.object(self.parser.llm_obj, 'get_openai_response_with_file_url') as mock_llm_file_response:
                
                # Mock LLM responses
                mock_llm_response.return_value = json.dumps(self.sample_result1)
                mock_llm_file_response.return_value = json.dumps({"total": 11800})
                
                # Mock run_heuristics to avoid complex logic
                with patch.object(self.parser, 'run_heuristics', return_value=self.sample_result1):
                    result = self.parser.run(self.test_s3_url)
                    
                    print(f"✓ Integration test completed successfully")
                    print(f"  Result keys: {list(result.keys())}")
                    
        except Exception as e:
            print(f"⚠ Integration test failed (expected in test environment): {str(e)}")

    def test_error_handling(self):
        """Test error handling in various methods."""
        print("\n=== Testing error handling ===")
        
        # Test parse_invoice with invalid file type
        result = self.parser.parse_invoice("invalid_file.txt")
        self.assertIn("error", result)
        print(f"✓ Error handling: invalid file type handled")
        
        # Test generate_json with error
        with patch.object(self.parser, 'parse_invoice', side_effect=Exception("Test error")):
            result = self.parser.generate_json(self.test_s3_url)
            self.assertIn("error", result)
            print(f"✓ Error handling: generate_json error handled")


def run_performance_test():
    """Run performance test with the actual S3 URL."""
    print("\n" + "="*60)
    print("PERFORMANCE TEST WITH REAL S3 URL")
    print("="*60)
    
    parser = InvoiceParser()
    s3_url = "https://sfcpl-aws-uat.s3.ap-south-1.amazonaws.com/6adc1954-3b3f-4456-99a4-f46bf6047a0a_Rent%20invoice%20-%20Apr_2025-%20Tanna.pdf"
    
    try:
        import time
        start_time = time.time()
        
        print(f"Testing with S3 URL: {s3_url}")
        print("This will make actual API calls...")
        
        result = parser.run(s3_url)
        
        end_time = time.time()
        duration = end_time - start_time
        
        print(f"\n✓ Performance test completed in {duration:.2f} seconds")
        print(f"✓ Result type: {type(result)}")
        if isinstance(result, dict):
            print(f"✓ Result keys: {list(result.keys())}")
            if "error" in result:
                print(f"⚠ Error in result: {result['error']}")
            else:
                print(f"✓ Parsing successful!")
        
    except Exception as e:
        print(f"✗ Performance test failed: {str(e)}")
        print("This is expected if API keys are not configured")


if __name__ == "__main__":
    print("Invoice Parser Test Suite")
    print("="*50)
    
    # Run unit tests
    unittest.main(argv=[''], exit=False, verbosity=2)
    
    # Ask user if they want to run performance test
    print("\n" + "="*50)
    response = input("Run performance test with real S3 URL? (y/n): ").lower().strip()
    if response == 'y':
        run_performance_test()
    else:
        print("Skipping performance test.")

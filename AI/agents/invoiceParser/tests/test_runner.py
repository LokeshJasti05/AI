#!/usr/bin/env python3
"""
Simple test runner for InvoiceParser methods
Run this script to test the invoice parser functionality
"""

import os
import sys
import json
import time
from unittest.mock import Mock, patch

# Add Django project to path
sys.path.append('/home/chandrahaas/codes/SaarathiFinance/test-apis')

# Set Django settings
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'apis_djangoproject.SFCPL_APIS_dj.settings')

import django
django.setup()

from AI.agents.invoiceParser.parser import InvoiceParser
from AI.agents.invoiceParser.heuristics import Heuristics


def test_compare_results():
    """Test the compare_results method with various scenarios."""
    print("\n" + "="*60)
    print("TESTING compare_results() METHOD")
    print("="*60)
    
    parser = InvoiceParser()
    
    # Test data
    result1 = {
        "invoice_date": "2025-04-01",
        "vendor_name": "Tanna Rentals",
        "total": 11800,
        "gst%": 18,
        "vendor_pan": "ABCDE1234F"
    }
    
    result2 = {
        "invoice_date": "2025-04-01", 
        "vendor_name": "Tanna Rentals",
        "total": 11800,
        "gst%": 18,
        "vendor_pan": "ABCDE1234F"
    }
    
    # Test 1: Identical results
    print("\n1. Testing identical results:")
    are_same, mismatched = parser.compare_results(result1, result2)
    print(f"   ✓ are_same: {are_same}, mismatched: {mismatched}")
    
    # Test 2: r1 is null, r2 has value
    print("\n2. Testing r1=null, r2=value:")
    result1_null = result1.copy()
    result1_null["vendor_name"] = None
    result2_value = result2.copy()
    result2_value["vendor_name"] = "Tanna Rentals"
    
    are_same, mismatched = parser.compare_results(result1_null, result2_value)
    print(f"   ✓ r1 vendor_name after: {result1_null['vendor_name']}")
    print(f"   ✓ are_same: {are_same}, mismatched: {mismatched}")
    print(f"   ✓ vendor_name in mismatched: {'vendor_name' in mismatched}")
    
    # Test 3: Both are null
    print("\n3. Testing both null:")
    result1_null2 = result1.copy()
    result1_null2["vendor_pan"] = None
    result2_null2 = result2.copy()
    result2_null2["vendor_pan"] = None
    
    are_same, mismatched = parser.compare_results(result1_null2, result2_null2)
    print(f"   ✓ are_same: {are_same}, mismatched: {mismatched}")
    print(f"   ✓ vendor_pan in mismatched: {'vendor_pan' in mismatched}")
    
    # Test 4: Different values
    print("\n4. Testing different values:")
    result1_diff = result1.copy()
    result1_diff["total"] = 12000
    result2_diff = result2.copy()
    result2_diff["total"] = 11800
    
    are_same, mismatched = parser.compare_results(result1_diff, result2_diff)
    print(f"   ✓ are_same: {are_same}, mismatched: {mismatched}")
    print(f"   ✓ total in mismatched: {'total' in mismatched}")


def test_run_heuristics():
    """Test the run_heuristics method."""
    print("\n" + "="*60)
    print("TESTING run_heuristics() METHOD")
    print("="*60)
    
    parser = InvoiceParser()
    
    # Test data
    test_result = {
        "saarathi_gstin": "27ABCDE1234F1Z5",
        "vendor_gstin": "27FGHIJ5678K9L2",
        "state": "MAHARASHTRA",
        "pos": "MAHARASHTRA",
        "vendor_state": "MAHARASHTRA",
        "vendor_pan": "ABCDE1234F",
        "cgst": 900,
        "sgst": 900,
        "igst": 0,
        "base_amount": 10000,
        "gst%": 18,
        "total": 11800
    }
    
    print("\n1. Testing heuristics with no differences:")
    # Mock compare_results to return no differences
    with patch.object(parser, 'compare_results', return_value=(True, [])):
        result = parser.run_heuristics("test_url", test_result)
        print(f"   ✓ Result returned: {type(result)}")
        print(f"   ✓ State: {result.get('state')}")
        print(f"   ✓ POS: {result.get('pos')}")
        print(f"   ✓ GST%: {result.get('gst%')}")
        print(f"   ✓ Total: {result.get('total')}")
    
    print("\n2. Testing heuristics with differences:")
    # Mock compare_results to return differences
    with patch.object(parser, 'compare_results', return_value=(False, ["gst%", "total"])):
        # Mock checker method
        with patch.object(parser, 'checker', return_value=test_result):
            result = parser.run_heuristics("test_url", test_result)
            print(f"   ✓ Checker was called: {parser.checker.called}")
            print(f"   ✓ Result returned: {type(result)}")


def test_fallback():
    """Test the fallback method."""
    print("\n" + "="*60)
    print("TESTING fallback() METHOD")
    print("="*60)
    
    parser = InvoiceParser()
    
    mismatched_fields = ["total", "gst%", "vendor_name", "summary"]
    result1 = {"total": 12000, "gst%": 20, "vendor_name": "Test Vendor", "summary": "Test"}
    result2 = {"total": 11800, "gst%": 18, "vendor_name": "Test Vendor", "summary": "Test"}
    
    print(f"\nMismatched fields: {mismatched_fields}")
    print("Critical fields: invoice_date, vendor_name, invoice_number, saarathi_gstin, branch, state, pos, vendor_gstin, vendor_state, vendor_pan, gst%, base_amount, cgst, sgst, igst, total, invoice_type")
    
    # Mock checker and run_heuristics
    with patch.object(parser, 'checker', return_value=result1) as mock_checker, \
         patch.object(parser, 'run_heuristics', return_value=result1) as mock_heuristics:
        
        result = parser.fallback("test_url", mismatched_fields, result1, result2)
        
        print(f"\n✓ Fallback completed")
        print(f"✓ Checker called: {mock_checker.called}")
        print(f"✓ Run_heuristics called: {mock_heuristics.called}")
        
        # Check which fields were passed to checker (should be critical ones only)
        if mock_checker.called:
            critical_mismatch = mock_checker.call_args[0][1]  # Second argument
            print(f"✓ Critical mismatches passed to checker: {critical_mismatch}")


def test_checker():
    """Test the checker method."""
    print("\n" + "="*60)
    print("TESTING checker() METHOD")
    print("="*60)
    
    parser = InvoiceParser()
    
    mismatched_fields = ["total", "gst%"]
    result1 = {"total": 12000, "gst%": 20, "vendor_name": "Test Vendor"}
    result2 = {"total": 11800, "gst%": 18, "vendor_name": "Test Vendor"}
    
    # Mock LLM response
    mock_response = '{"total": 11800, "gst%": 18}'
    
    with patch.object(parser.llm_obj, 'get_openai_response_with_file_url', return_value=mock_response) as mock_llm:
        result = parser.checker("test_url", mismatched_fields, result1, result2)
        
        print(f"\n✓ Checker completed")
        print(f"✓ LLM called: {mock_llm.called}")
        print(f"✓ Result total: {result.get('total')}")
        print(f"✓ Result gst%: {result.get('gst%')}")
        print(f"✓ Original vendor_name preserved: {result.get('vendor_name')}")


def test_run_method():
    """Test the run method."""
    print("\n" + "="*60)
    print("TESTING run() METHOD")
    print("="*60)
    
    parser = InvoiceParser()
    
    # Test data
    sample_result = {
        "invoice_date": "2025-04-01",
        "vendor_name": "Tanna Rentals",
        "total": 11800,
        "gst%": 18
    }
    
    print("\n1. Testing run with matching results:")
    # Mock generate_json to return same results twice
    with patch.object(parser, 'generate_json', return_value=sample_result) as mock_generate, \
         patch.object(parser, 'run_heuristics', return_value=sample_result) as mock_heuristics:
        
        result = parser.run("test_url")
        
        print(f"   ✓ Generate_json called: {mock_generate.call_count} times")
        print(f"   ✓ Run_heuristics called: {mock_heuristics.called}")
        print(f"   ✓ Result type: {type(result)}")
    
    print("\n2. Testing run with mismatched results:")
    # Create different results
    result1_diff = sample_result.copy()
    result1_diff["total"] = 12000
    result2_diff = sample_result.copy()
    result2_diff["total"] = 11800
    
    with patch.object(parser, 'generate_json', side_effect=[result1_diff, result2_diff]) as mock_generate, \
         patch.object(parser, 'fallback', return_value=sample_result) as mock_fallback:
        
        result = parser.run("test_url")
        
        print(f"   ✓ Generate_json called: {mock_generate.call_count} times")
        print(f"   ✓ Fallback called: {mock_fallback.called}")
        print(f"   ✓ Result type: {type(result)}")


def test_with_real_s3_url():
    """Test with the actual S3 URL provided."""
    print("\n" + "="*60)
    print("TESTING WITH REAL S3 URL")
    print("="*60)
    
    s3_url = "https://sfcpl-aws-uat.s3.ap-south-1.amazonaws.com/6adc1954-3b3f-4456-99a4-f46bf6047a0a_Rent%20invoice%20-%20Apr_2025-%20Tanna.pdf"
    
    print(f"S3 URL: {s3_url}")
    print("This will make actual API calls...")
    
    try:
        parser = InvoiceParser()
        
        start_time = time.time()
        result = parser.run(s3_url)
        end_time = time.time()
        
        duration = end_time - start_time
        
        print(f"\n✓ Test completed in {duration:.2f} seconds")
        print(f"✓ Result type: {type(result)}")
        
        if isinstance(result, dict):
            print(f"✓ Result keys: {list(result.keys())}")
            
            if "error" in result:
                print(f"⚠ Error in result: {result['error']}")
            else:
                print("✓ Parsing successful!")
                # Show some key fields
                key_fields = ["invoice_date", "vendor_name", "total", "gst%"]
                for field in key_fields:
                    if field in result:
                        print(f"   {field}: {result[field]}")
        
    except Exception as e:
        print(f"✗ Test failed: {str(e)}")
        print("This is expected if API keys are not configured or network issues occur")


def main():
    """Run all tests."""
    print("Invoice Parser Test Suite")
    print("="*60)
    
    # Run individual method tests
    test_compare_results()
    test_run_heuristics()
    test_fallback()
    test_checker()
    test_run_method()
    
    # Ask about real S3 URL test
    print("\n" + "="*60)
    response = input("Run test with real S3 URL? (y/n): ").lower().strip()
    if response == 'y':
        test_with_real_s3_url()
    else:
        print("Skipping real S3 URL test.")
    
    print("\n" + "="*60)
    print("All tests completed!")


if __name__ == "__main__":
    main()

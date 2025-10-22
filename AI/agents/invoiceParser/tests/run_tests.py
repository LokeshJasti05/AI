"""
Django test runner for InvoiceParser methods
Run this using: python manage.py test AI.agents.invoiceParser.tests
"""

import os
import sys
import django
from django.conf import settings
from django.test.utils import get_runner

def run_tests():
    """Run the Django tests for InvoiceParser."""
    
    # Set up Django
    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'apis_djangoproject.SFCPL_APIS_dj.settings')
    django.setup()
    
    # Get test runner
    TestRunner = get_runner(settings)
    test_runner = TestRunner()
    
    # Run tests
    failures = test_runner.run_tests(["AI.agents.invoiceParser.tests"])
    
    return failures

if __name__ == "__main__":
    failures = run_tests()
    if failures:
        sys.exit(1)
    else:
        print("\n✓ All tests passed!")

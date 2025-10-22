ABOUT THE SYSTEM:
Invoice parser, whose job is to take an invoice and parse the required fields from the invoice. The fields are preset and all are mandatory.

TYPES OF RESPONSES:
1.This application will always return a JSON output with the required fields. 
2.If the invoice is not parsed correctly, the application will return an error message.
3. If any fields were not present in the invoice, the application will return null for that field.
4. The expected_output will not have summaries whereas the output will have summaries. 
5. In the responses both null values,empty strings and  are considered as same.
6. In case of numbers, null values and empty strings are considered as 0.
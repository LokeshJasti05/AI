**About the Evaluation Framework:**

*documentations*
You need to store a markdown file in this directory which will contain two things:
1. ABOUT THE SYSTEM: This will contain the description of the system that you are evaluating.
2. TYPES OF RESPONSES: This will contain the types of responses that the system is expected to return.

*evalDatasets*
You need to store a CSV file in this directory which will contain the data that you are evaluating.
every dataset must contain the following columns:
1. input: The input to the system.
2. input_url: The URL of the input image/screenshot.
3. expected_output: The expected output of the system.
4. context: The context of the input.

Even if any of the columns above are not required for the agent, you still need to include them in the dataset but can leave all the fields as empty
**example**
input        | input_url | expected_output | context |
hello        |           | HI              |         |
good morning |           | GOOD MORNING    |         |


*evalTests*
Your test results from the evaluator will be stored in this directory. Import the csv into any software like excel, google sheets, etc. to view the results.



**The Evaluator Class:**
constructor takes the following fields:
1. documentation path -> markdown file(documentations directory)
2. dataset path       -> csv file(evalDatasets directory)
3. agent              -> any AI application should be encapsulated into an Agent class (implements AgentAbstractClass), pass its object into the constructor.
4. image type         -> the metadata you are sending is image / file? -> by default : image
5. generate html      -> generates a html report with which you view the evals -> by default : False


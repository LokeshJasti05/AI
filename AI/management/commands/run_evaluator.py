from django.core.management.base import BaseCommand, CommandError
from AI.evals import Evaluator
from AI.agents import SupportAgent
import os


class Command(BaseCommand):
    help = 'Run the AI agent evaluator on a dataset'

    def add_arguments(self, parser):
        parser.add_argument(
            'dataset_path',
            type=str,
            help='Path to the evaluation dataset CSV file'
        )
        parser.add_argument(
            '--agent',
            type=str,
            default='support',
            choices=['support', 'invoice'],
            help='Type of agent to evaluate (default: support)'
        )

    def handle(self, *args, **options):
        dataset_path = options['dataset_path']
        agent_type = options['agent']
        
        # Check if dataset file exists
        if not os.path.exists(dataset_path):
            raise CommandError(f'Dataset file not found: {dataset_path}')
        
        self.stdout.write(self.style.SUCCESS(f'\n{"="*80}'))
        self.stdout.write(self.style.SUCCESS('AI AGENT EVALUATOR'))
        self.stdout.write(self.style.SUCCESS(f'{"="*80}'))
        self.stdout.write(f'Dataset: {dataset_path}')
        self.stdout.write(f'Agent Type: {agent_type}\n')
        
        # Initialize the agent based on type
        if agent_type == 'support':
            agent = SupportAgent()
            self.stdout.write('Initializing SupportAgent...')
        elif agent_type == 'invoice':
            from AI.agents import InvoiceAgent
            agent = InvoiceAgent()
            self.stdout.write('Initializing InvoiceAgent...')
        
        # Create evaluator instance
        self.stdout.write('Creating evaluator...')
        evaluator = Evaluator(dataset_path=dataset_path, agent=agent)
        
        # Run evaluation on all test cases
        self.stdout.write(self.style.WARNING('\nStarting evaluation...\n'))
        result_df = evaluator.evaluate_all()
        
        # Print summary
        total = len(result_df)
        passed = (result_df['status'] == True).sum()
        failed = (result_df['status'] == False).sum()
        pass_rate = (passed/total*100) if total > 0 else 0
        
        self.stdout.write(self.style.SUCCESS(f'\n{"="*80}'))
        self.stdout.write(self.style.SUCCESS('EVALUATION SUMMARY'))
        self.stdout.write(self.style.SUCCESS(f'{"="*80}'))
        self.stdout.write(f'Total test cases: {total}')
        self.stdout.write(self.style.SUCCESS(f'Passed: {passed}'))
        self.stdout.write(self.style.ERROR(f'Failed: {failed}'))
        self.stdout.write(f'Pass rate: {pass_rate:.2f}%')
        self.stdout.write(self.style.SUCCESS(f'{"="*80}\n'))
        
        # Success message based on pass rate
        if pass_rate >= 80:
            self.stdout.write(self.style.SUCCESS(f'✓ Excellent! Pass rate is {pass_rate:.2f}%'))
        elif pass_rate >= 60:
            self.stdout.write(self.style.WARNING(f'⚠ Good, but could be better. Pass rate is {pass_rate:.2f}%'))
        else:
            self.stdout.write(self.style.ERROR(f'✗ Needs improvement. Pass rate is {pass_rate:.2f}%'))


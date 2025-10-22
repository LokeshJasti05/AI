"""
AI Base Classes Package
========================

This package provides base classes for various AI components including:
- RAG (Retrieval-Augmented Generation)
- EvaluationFramework
- CrewAI

All classes can be imported directly from this package:
    from baseclasses import VectorEngine, VectorStore, BaseRag

Author: Your Team
"""

# Import all classes from submodules
from .RAG import VectorEngine, VectorStore, BaseRag
# from .CrewAI import <classes when implemented>
from .Agent import AgentBase

# Define what's available when doing "from baseclasses import *"
__all__ = [
    # RAG classes
    'VectorEngine',
    'VectorStore',
    'BaseRag',
    'AgentBase',
    # Add CrewAI classes here when implemented
]

# Package metadata
__version__ = '0.1.0'
__author__ = 'Chandrahaas'


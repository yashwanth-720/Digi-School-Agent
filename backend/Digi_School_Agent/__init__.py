import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(__file__)))

from agent.agent import root_agent

__all__ = ['root_agent']
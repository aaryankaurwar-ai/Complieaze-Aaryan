from abc import ABC, abstractmethod

class RcmAnalyzer(ABC):
    """
    Abstract base class to enforce the generate_rcm() method
    for all analyzer classes (SOP, Circular, Policy, etc.)
    """

    @abstractmethod
    def generate_rcm(self, *args, **kwargs):
        """
        Child classes (e.g., SopRcmAnalyzer) must implement this.
        Arguments are flexible so no signature change is required.
        """
        pass

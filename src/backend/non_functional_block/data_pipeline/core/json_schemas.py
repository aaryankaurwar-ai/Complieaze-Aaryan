from pydantic import BaseModel, Field, RootModel
from typing import List,Union, Literal,Optional

class ChecklistActionItem(BaseModel):
    short_title: str = Field(
        ...,
        title="Short Title",
        description="This will be a short title for the action item"
    )
    action_item: str = Field(
        ...,
        title="Action Item",
        description=(
            "A detailed description of the action item, what the auditor is supposed to do. "
            "Include all the relevant information."
        )
    )

class ActionChecklist(BaseModel):
    checklist: List[ChecklistActionItem] = Field(
        ...,
        title="Checklist",
        description="List of action items that need to be checked during the audit"
    )

class ChecklistActionTextSpanItem(BaseModel):
    short_title: str = Field(
        ...,
        title="Short Title",
        description="Title of the checklist action item"
    )
    text_span: str = Field(
        ...,
        title="Text Span",
        description="The span of text corresponding to the checklist item"
    )

class ActionChecklistTextSpan(BaseModel):
    checklist: List[ChecklistActionTextSpanItem] = Field(
        ...,
        title="Checklist",
        description="List of checklist items with their corresponding text spans"
    )
    
class ChecklistAuditStepItem(BaseModel):
    short_title: str = Field(
        ...,
        title="Short Title",
        description="Title of the action item"
    )
    steps_required: List[str] = Field(
        ...,
        title="Steps Required",
        description="List of individual steps required to complete the action item"
    )

class StepChecklist(BaseModel):
    checklist: List[ChecklistAuditStepItem] = Field(
        ...,
        title="Checklist",
        description="List of action items and their corresponding required steps"
    )
    
class RelevanceResponse(BaseModel):
    relevant: str = Field(
        ...,
        title="Relevance",
        description="Answer should be 'yes' or 'no' depending on your conclusion"
    )
    
class HeaderTextPair(BaseModel):
    header: str = Field(
        ...,
        title="Header",
        description="Actual header of the section (include the complete header)"
    )
    text: str = Field(
        ...,
        title="Text",
        description="Short chunk of text to match the header by"
    )

class HeaderSection(BaseModel):
    headers: List[HeaderTextPair] = Field(
        ...,
        title="Headers",
        description="List of header-text pairs representing sections and their matching content"
    )
    
class SummaryResponse(BaseModel):
    summary: Union[str, List[str]] = Field(
        ...,
        title="Summary",
        description="A concise summary (string or bullet-point list) of the text for compliance audit purposes."
    )

class KnowledgeGraph(BaseModel):
    document_type: str = Field(
        ...,
        title="Document Type",
        description="Whether the document is an Act, Regulation, Master_Direction, Circular or Master_Circular"
    )
    document_identifier: str = Field(
        ...,
        title="Document Identifier",
        description="Reference number or the name of the Circular, Act or Regulation being referred"
    )
    date: str = Field(
        ...,
        title="Date",
        description="Date associated with the document: in DD-MM-YYYY format for circulars/directions or year for Acts/Regulations"
    )
    explanation: str = Field(
        ...,
        title="Explanation",
        description="Details the specific section or clause of the referenced document and provides concise context or rationale for its reference. "
                    "If not available, use 'Not available'."
    )

class DocumentKnowledgeGraphSchema(BaseModel):
    referredDocuments: List[KnowledgeGraph] = Field(
        ...,
        title="Referred Documents",
        description="List of documents that are referred to in the current circular, including context and rationale"
    )
    changedDocuments: List[KnowledgeGraph] = Field(
        ...,
        title="Changed Documents",
        description="List of documents that are being changed or modified in the current circular"
    )
    
class RephrasedChecklistPoint(BaseModel):
    action_item: str = Field(
        ...,
        title="Action Item",
        description="Checklist action item phrased from the perspective of an Auditor. "
                    "Avoids terms like 'ensure' and uses 'review', 'verify', or 'check' instead.",
        examples=[
            {
                "action_item": "Review loan records to verify that finance was extended only to borrowers who intended to let out the purchased house on a rental basis due to posting outside headquarters or employer-provided accommodation."
            },
            {
                "action_item": "Verify that a copy of the sanctioned plan from a competent authority is on file before the home loan for construction on a plot owned by the applicant is sanctioned."
            }
        ]
    )
    
class RephrasedActionSteps(BaseModel):
    action_steps: List[str] = Field(
        ...,
        title="Action Steps",
        description="List of action steps rephrased from the perspective of an Auditor. "
                    "Avoid using 'ensure' and use terms like 'review', 'verify', or 'check' instead.",
        examples=[
            {
                "action_steps": [
                    "Review loan applications to confirm that the intended use of the property is clearly stated.",
                    "Verify that the stated intended use of the property aligns with residential purposes.",
                    "Confirm that no loans have been approved for applicants intending to use the residential property for commercial purposes."
                ]
            },
            {
                "action_steps": [
                    "Review loan records and verify that finance is only extended to borrowers who propose to let out the purchased house on a rental basis due to posting outside headquarters or employer-provided accommodation."
                ]
            }
        ]
    )
    

class ExtractedRiskItem(BaseModel):
    process_name: str = Field(..., description="High-level business process name")
    subprocess_name: str = Field(..., description="Lower-level subprocess name within the main process")
    
    risk_description: str = Field(
        ..., 
        description="One-line concise, auditor-friendly risk description"
    )

    risk_type: Literal["Financial", "Operational", "Regulatory", "Reputational"] = Field(
        ..., description="Type/category of risk"
    )

    control_description: str = Field(
        ..., 
        description="Assertive narrative of all control steps mitigating the risk"
    )

class UnifiedExtractionResponse(RootModel[List[ExtractedRiskItem]]):
    root: List[ExtractedRiskItem]
    

class InherentRiskEvaluation(BaseModel):
    likelihood_of_occurrence_score: int = Field(..., ge=1, le=5)
    impact_of_occurrence_score: int = Field(..., ge=1, le=5)
    inherent_risk_score: int = Field(..., description="Likelihood × Impact")
    
    inherent_risk_rating: Literal[
        "Low Risk",
        "Medium Risk",
        "High Risk",
        "Very High Risk",
        "Significant Risk"
    ] = Field(...)

class InherentRiskEvaluationResponse(RootModel[List[InherentRiskEvaluation]]):
    root: List[InherentRiskEvaluation]
    
class ProcessDescription(BaseModel):
    process_description: str = Field(
        ..., description="Detailed SOP-based steps related to the control"
    )

    applications_used: str = Field(
        ..., 
        description="List of applications used in SOP, 'NA' if none"
    )
    
class ControlAssessment(BaseModel):

    control_weightage: float = Field(
        ..., 
        description="Weightage based on inherent risk score (1.00–1.10)"
    )

    control_design_score: int = Field(..., ge=1, le=5)
    control_effectiveness_score: int = Field(..., ge=1, le=5)

    control_risk_score: str = Field(..., description="Composite score")
    control_risk_percentage: str = Field(..., description="0–100% strength")
    
    control_risk_rating: Literal[
        "Robust",
        "Effective",
        "Satisfactory",
        "Improvement Needed",
        "Significant Improvement Needed"
    ] = Field(...)

    residual_risk_score: str = Field(..., description="Calculated post-control risk")
    
    residual_risk_rating: Literal[
        "Low",
        "Medium",
        "High",
        "Very High",
        "Significant"
    ] = Field(...)

    control_effective_date: str = Field(..., description="Implementation date or NA")
    control_owner: str = Field(..., description="Person/role responsible or NA")

class ControlAssessmentResponse(RootModel[List[ControlAssessment]]):
    root: List[ControlAssessment]

class ControlMetadataEnhanced(BaseModel):

    control_nature: Literal[
        "Preventive",
        "Detective",
        "Corrective"
    ] = Field(..., description="Nature of the control: Preventive/Detective/Corrective")

    control_type: Literal[
        "Manual",
        "Automated",
        "Semi-Automated"
    ] = Field(..., description="Type of control: whether performed manually, by system, or hybrid")

    frequency: Literal[
        "Ongoing",
        "Daily",
        "Weekly",
        "Monthly",
        "Quarterly",
        "Annually"
    ] = Field(..., description="Frequency of performing the control")

    financial_statement_assertions: List[
        Literal[
            "Completeness",
            "Existence/Occurrence",
            "Accuracy",
            "Valuation",
            "Rights & Obligations",
            "Disclosure"
        ]
    ] = Field(..., description="Assertions addressed by this control")

class ControlMetadataEnhancedResponse(RootModel[List[ControlMetadataEnhanced]]):
    root: List[ControlMetadataEnhanced]


class SampleSizeResponse(BaseModel):
    sample_size: str = Field(
        ...,
        description="Sample size number based on frequency and risk rating mapping table"
    )


class TODResponse(BaseModel):
    tod: Literal["Pass", "Fail"] = Field(
        ...,
        description="Test of Design evaluation result"
    )


class DataAnalyticsResponse(BaseModel):
    DA_Performed: Literal["Yes", "No"] = Field(
        ..., description="Whether data analytics can be performed"
    )

    DA_Scenario: str = Field(
        ..., description="One-line DA scenario or 'Not applicable – manual validation required.'"
    )

    Additional_DA_Identification: List[str] = Field(
        ..., description="List of DA-specific testing steps or ['No additional DA steps mentioned.']"
    )

    Source_of_DA: str = Field(
        ..., description="Explicitly mentioned source system or 'NA' or 'Data source not specified.'"
    )
    
class RegulationsExtractionResponse(RootModel[List[str]]):
    root: List[str] = Field(
        ..., description="List of extracted regulatory sentences"
    )


class RegulatoryProcessItem(BaseModel):
    process_name: str = Field(..., description="Main regulatory process name")

    subprocess_name: List[str] = Field(
        ..., description="List of subprocesses/activities"
    )

    description: str = Field(..., description="Purpose of the regulatory requirement")

    systems_mandated: List[str] = Field(
        ..., description="List of mandated systems, tools, or platforms"
    )

    responsible_entities: List[str] = Field(
        ..., description="Entities or roles responsible for compliance"
    )

    key_compliance_activities: List[str] = Field(
        ..., description="Main compliance actions required by regulation"
    )

    documentation_required: List[str] = Field(
        ..., description="Documents required as per regulation"
    )

    timelines: List[str] = Field(
        ..., description="Deadlines or frequencies mandated"
    )
    
class RegulatoryProcessExtractionResponse(RootModel[List[RegulatoryProcessItem]]):
    root: List[RegulatoryProcessItem]


class RiskExtractionItem(BaseModel):
    process_name: str = Field(..., description="Process name carried from input")

    subprocess_name: str = Field(..., description="Subprocess carried from input")

    risk_type: str = Field(
        ..., 
        description="One or more types: Financial, Operational, Regulatory, Reputational"
    )

    risk_description: str = Field(
        ..., description="Risk description aligned with process text"
    )

    risk_triggers: List[str] = Field(
        ..., description="List of events or conditions that trigger the risk"
    )

    potential_impact: str = Field(
        ..., description="Consequences if risk materializes"
    )

    risk_priority: Literal["High", "Medium", "Low"] = Field(
        ..., description="Risk priority"
    )


class RiskExtractionResponse(RootModel[List[RiskExtractionItem]]):
    root: List[RiskExtractionItem]
    
    
class RAGControlGenerationResponse(BaseModel):
    control_title: str = Field(
        ..., description="Concise control set title"
    )

    control_description_steps: List[str] = Field(
        ..., description="List of control steps in regulatory format"
    )

    control_rationale: str = Field(
        ..., description="Explanation of how control mitigates the risk"
    )

    regulatory_content_used: str = Field(
        ..., description="Summary of regulatory content extracted from pages"
    )

    pages_referenced: List[str] = Field(
        ..., description="Page numbers used to create the controls"
    )
    
class EnhancedControlMetadata(BaseModel):
    control_nature: Literal["Preventive", "Detective", "Corrective"] = Field(
        ..., description="Nature of the control: Preventive/Detective/Corrective"
    )

    control_type: Literal["Manual", "Automated", "Semi-Automated"] = Field(
        ..., description="Type of control: whether performed manually, by system, or hybrid"
    )

    frequency: Literal[
        "Ongoing",
        "Daily",
        "Weekly",
        "Monthly",
        "Quarterly",
        "Annually"
    ] = Field(
        ..., description="Frequency of the control"
    )

    financial_statement_assertions: List[
        Literal[
            "Completeness",
            "Existence/Occurrence",
            "Accuracy",
            "Valuation",
            "Rights & Obligations",
            "Disclosure"
        ]
    ] = Field(
        ..., description="Assertions supported by the control"
    )

    automation_level: Optional[str] = Field(
        None, description="Percentage automation level (0-100)"
    )

    key_performance_indicators: List[str] = Field(
        ..., description="KPIs used for monitoring control performance"
    )

    control_effectiveness_measures: List[str] = Field(
        ..., description="Metrics used to assess control effectiveness"
    )


class EnhancedMetadataResponse(RootModel[List[EnhancedControlMetadata]]):
    root: List[EnhancedControlMetadata]
    
    
class ChecklistItem(BaseModel):
    short_title: str = Field(
        ..., description="Short title for the action item"
    )

    action_item: str = Field(
        ..., description="Full auditor-focused checklist action"
    )


class AuditChecklistResponse(BaseModel):
    checklist: List[ChecklistItem]



class ChecklistStepsItem(BaseModel):
    short_title: str = Field(..., description="Title of checklist item")

    steps_required: List[str] = Field(
        ..., description="2–3 practical audit test steps"
    )


class ChecklistStepsResponse(BaseModel):
    checklist: List[ChecklistStepsItem]


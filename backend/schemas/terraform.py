"""Schemas for Terraform generation, validation, and planning."""

from typing import List, Optional

from pydantic import BaseModel, Field


class TerraformFile(BaseModel):
    """A generated or validated Terraform file."""

    filename: str = Field(..., description="File path, e.g. main.tf, variables.tf")
    content: str = Field(..., description="HCL code content")


class TerraformGenerateRequest(BaseModel):
    """Request payload to synthesize Terraform definitions from prompt."""

    description: str = Field(
        ..., min_length=3, description="Natural language description of infrastructure"
    )
    provider: str = Field(default="aws", description="Target cloud provider, e.g. aws")
    region: str = Field(default="us-east-1", description="Target region")
    language: str = Field(default="en", description="Natural language used in comments")


class TerraformGenerateResponse(BaseModel):
    """Response containing synthesized Terraform code."""

    files: List[TerraformFile]
    description: str
    estimated_cost: Optional[str] = None
    risk_level: str = "low"


class TerraformValidateRequest(BaseModel):
    """Request payload to validate Terraform files."""

    files: List[TerraformFile] = Field(..., min_length=1)


class TerraformValidateResponse(BaseModel):
    """Result of validating Terraform configurations."""

    valid: bool
    errors: List[str] = Field(default_factory=list)
    warnings: List[str] = Field(default_factory=list)
    formatted_files: Optional[List[TerraformFile]] = None


class TerraformPlanResponse(BaseModel):
    """Parsed output of a Terraform plan execution."""

    plan_output: str
    resources_to_add: int = 0
    resources_to_change: int = 0
    resources_to_destroy: int = 0
    estimated_cost: Optional[str] = None
    is_simulated: bool = True


class TerraformApplyRequest(BaseModel):
    """Request payload to simulate applying Terraform files."""

    files: List[TerraformFile] = Field(..., min_length=1)
    name: str = Field(default="nexora-terraform-deployment", min_length=2, max_length=150)
    description: str = Field(default="Simulated Terraform apply from NEXORA workspace")
    provider: str = Field(default="aws")
    region: str = Field(default="us-east-1")


class DeploymentResponse(BaseModel):
    """Serialized Terraform deployment / execution history record."""

    id: str
    name: str
    description: str
    provider: str
    region: str
    status: str
    terraform_plan: Optional[str] = None
    terraform_config: Optional[str] = None
    initiated_by: str
    created_at: str
    completed_at: Optional[str] = None
    error_message: Optional[str] = None
    is_simulated: bool = True

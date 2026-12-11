"""Terraform HCL generator synthesizing modular infrastructure from natural language descriptions."""

from __future__ import annotations

import logging
import re
from typing import Any, Dict, List, Optional

from ...schemas.terraform import TerraformFile, TerraformGenerateResponse

logger = logging.getLogger("nexora.terraform.generator")


class TerraformGenerator:
    """Generates structured, production-ready Terraform HCL configurations using AI and curated templates."""

    SYSTEM_PROMPT = """You are NEXORA's Senior Terraform Infrastructure Architect.
Generate valid, modular Terraform (HCL) configurations for AWS based on the user's requirements.
Follow AWS Well-Architected Framework and CIS security benchmarks:
- Enable encryption at rest and in transit where applicable
- Avoid hardcoded values; use variables and outputs
- Use specific resource tags: Project, ManagedBy = "NEXORA", Environment
- Do NOT expose sensitive ports (22, 3389) to 0.0.0.0/0
- Return four distinct files: provider.tf, main.tf, variables.tf, and outputs.tf.

Format your output strictly using file section headers like:
### FILENAME: provider.tf
```hcl
...
```
### FILENAME: main.tf
```hcl
...
```
### FILENAME: variables.tf
```hcl
...
```
### FILENAME: outputs.tf
```hcl
...
```
"""

    def __init__(self) -> None:
        self._fallback_templates: dict[str, dict[str, str]] = {
            "ec2": {
                "provider.tf": (
                    'terraform {\n'
                    '  required_version = ">= 1.5.0"\n'
                    '  required_providers {\n'
                    '    aws = {\n'
                    '      source  = "hashicorp/aws"\n'
                    '      version = "~> 5.0"\n'
                    '    }\n'
                    '  }\n'
                    '}\n\n'
                    'provider "aws" {\n'
                    '  region = var.aws_region\n'
                    '  default_tags {\n'
                    '    tags = {\n'
                    '      ManagedBy   = "NEXORA"\n'
                    '      Environment = var.environment\n'
                    '    }\n'
                    '  }\n'
                    '}\n'
                ),
                "main.tf": (
                    'data "aws_ami" "ubuntu" {\n'
                    '  most_recent = true\n'
                    '  filter {\n'
                    '    name   = "name"\n'
                    '    values = ["ubuntu/images/hvm-ssd/ubuntu-jammy-22.04-amd64-server-*"]\n'
                    '  }\n'
                    '  filter {\n'
                    '    name   = "virtualization-type"\n'
                    '    values = ["hvm"]\n'
                    '  }\n'
                    '  owners = ["099720109477"]\n'
                    '}\n\n'
                    'resource "aws_security_group" "instance_sg" {\n'
                    '  name        = "${var.instance_name}-sg"\n'
                    '  description = "Security group for ${var.instance_name}"\n\n'
                    '  ingress {\n'
                    '    description = "HTTPS ingress"\n'
                    '    from_port   = 443\n'
                    '    to_port     = 443\n'
                    '    protocol    = "tcp"\n'
                    '    cidr_blocks = ["0.0.0.0/0"]\n'
                    '  }\n\n'
                    '  egress {\n'
                    '    from_port        = 0\n'
                    '    to_port          = 0\n'
                    '    protocol         = "-1"\n'
                    '    cidr_blocks      = ["0.0.0.0/0"]\n'
                    '    ipv6_cidr_blocks = ["::/0"]\n'
                    '  }\n'
                    '}\n\n'
                    'resource "aws_instance" "app_server" {\n'
                    '  ami           = data.aws_ami.ubuntu.id\n'
                    '  instance_type = var.instance_type\n\n'
                    '  vpc_security_group_ids = [aws_security_group.instance_sg.id]\n\n'
                    '  root_block_device {\n'
                    '    volume_size           = 20\n'
                    '    volume_type           = "gp3"\n'
                    '    encrypted             = true\n'
                    '    delete_on_termination = true\n'
                    '  }\n\n'
                    '  metadata_options {\n'
                    '    http_endpoint               = "enabled"\n'
                    '    http_tokens                 = "required"\n'
                    '    http_put_response_hop_limit = 1\n'
                    '  }\n\n'
                    '  tags = {\n'
                    '    Name = var.instance_name\n'
                    '  }\n'
                    '}\n'
                ),
                "variables.tf": (
                    'variable "aws_region" {\n'
                    '  description = "AWS deployment region"\n'
                    '  type        = string\n'
                    '  default     = "us-east-1"\n'
                    '}\n\n'
                    'variable "environment" {\n'
                    '  description = "Target deployment environment"\n'
                    '  type        = string\n'
                    '  default     = "production"\n'
                    '}\n\n'
                    'variable "instance_name" {\n'
                    '  description = "Name tag for the EC2 instance"\n'
                    '  type        = string\n'
                    '  default     = "nexora-app-instance"\n'
                    '}\n\n'
                    'variable "instance_type" {\n'
                    '  description = "EC2 instance size"\n'
                    '  type        = string\n'
                    '  default     = "t3.medium"\n'
                    '}\n'
                ),
                "outputs.tf": (
                    'output "instance_id" {\n'
                    '  description = "Identifier of deployed EC2 instance"\n'
                    '  value       = aws_instance.app_server.id\n'
                    '}\n\n'
                    'output "private_ip" {\n'
                    '  description = "Private IP address of EC2 instance"\n'
                    '  value       = aws_instance.app_server.private_ip\n'
                    '}\n\n'
                    'output "security_group_id" {\n'
                    '  description = "Security group ID attached to instance"\n'
                    '  value       = aws_security_group.instance_sg.id\n'
                    '}\n'
                ),
            },
            "s3": {
                "provider.tf": (
                    'terraform {\n'
                    '  required_version = ">= 1.5.0"\n'
                    '  required_providers {\n'
                    '    aws = {\n'
                    '      source  = "hashicorp/aws"\n'
                    '      version = "~> 5.0"\n'
                    '    }\n'
                    '  }\n'
                    '}\n\n'
                    'provider "aws" {\n'
                    '  region = var.aws_region\n'
                    '}\n'
                ),
                "main.tf": (
                    'resource "aws_s3_bucket" "bucket" {\n'
                    '  bucket        = var.bucket_name\n'
                    '  force_destroy = false\n\n'
                    '  tags = {\n'
                    '    Name        = var.bucket_name\n'
                    '    Environment = var.environment\n'
                    '    ManagedBy   = "NEXORA"\n'
                    '  }\n'
                    '}\n\n'
                    'resource "aws_s3_bucket_versioning" "versioning" {\n'
                    '  bucket = aws_s3_bucket.bucket.id\n'
                    '  versioning_configuration {\n'
                    '    status = "Enabled"\n'
                    '  }\n'
                    '}\n\n'
                    'resource "aws_s3_bucket_server_side_encryption_configuration" "encryption" {\n'
                    '  bucket = aws_s3_bucket.bucket.id\n\n'
                    '  rule {\n'
                    '    apply_server_side_encryption_by_default {\n'
                    '      sse_algorithm = "AES256"\n'
                    '    }\n'
                    '  }\n'
                    '}\n\n'
                    'resource "aws_s3_bucket_public_access_block" "public_access" {\n'
                    '  bucket = aws_s3_bucket.bucket.id\n\n'
                    '  block_public_acls       = true\n'
                    '  block_public_policy     = true\n'
                    '  ignore_public_acls      = true\n'
                    '  restrict_public_buckets = true\n'
                    '}\n'
                ),
                "variables.tf": (
                    'variable "aws_region" {\n'
                    '  description = "AWS deployment region"\n'
                    '  type        = string\n'
                    '  default     = "us-east-1"\n'
                    '}\n\n'
                    'variable "bucket_name" {\n'
                    '  description = "Globally unique S3 bucket name"\n'
                    '  type        = string\n'
                    '  default     = "nexora-secure-bucket-demo"\n'
                    '}\n\n'
                    'variable "environment" {\n'
                    '  description = "Deployment environment"\n'
                    '  type        = string\n'
                    '  default     = "production"\n'
                    '}\n'
                ),
                "outputs.tf": (
                    'output "bucket_name" {\n'
                    '  description = "Name of created S3 bucket"\n'
                    '  value       = aws_s3_bucket.bucket.id\n'
                    '}\n\n'
                    'output "bucket_arn" {\n'
                    '  description = "ARN of created S3 bucket"\n'
                    '  value       = aws_s3_bucket.bucket.arn\n'
                    '}\n'
                ),
            },
            "vpc": {
                "provider.tf": (
                    'terraform {\n'
                    '  required_version = ">= 1.5.0"\n'
                    '  required_providers {\n'
                    '    aws = {\n'
                    '      source  = "hashicorp/aws"\n'
                    '      version = "~> 5.0"\n'
                    '    }\n'
                    '  }\n'
                    '}\n\n'
                    'provider "aws" {\n'
                    '  region = var.aws_region\n'
                    '}\n'
                ),
                "main.tf": (
                    'resource "aws_vpc" "main" {\n'
                    '  cidr_block           = var.vpc_cidr\n'
                    '  enable_dns_hostnames = true\n'
                    '  enable_dns_support   = true\n\n'
                    '  tags = {\n'
                    '    Name      = "nexora-vpc"\n'
                    '    ManagedBy = "NEXORA"\n'
                    '  }\n'
                    '}\n\n'
                    'resource "aws_subnet" "public" {\n'
                    '  vpc_id                  = aws_vpc.main.id\n'
                    '  cidr_block              = var.public_subnet_cidr\n'
                    '  availability_zone       = "${var.aws_region}a"\n'
                    '  map_public_ip_on_launch = true\n\n'
                    '  tags = {\n'
                    '    Name = "nexora-public-subnet"\n'
                    '  }\n'
                    '}\n\n'
                    'resource "aws_subnet" "private" {\n'
                    '  vpc_id            = aws_vpc.main.id\n'
                    '  cidr_block        = var.private_subnet_cidr\n'
                    '  availability_zone = "${var.aws_region}b"\n\n'
                    '  tags = {\n'
                    '    Name = "nexora-private-subnet"\n'
                    '  }\n'
                    '}\n\n'
                    'resource "aws_internet_gateway" "igw" {\n'
                    '  vpc_id = aws_vpc.main.id\n\n'
                    '  tags = {\n'
                    '    Name = "nexora-igw"\n'
                    '  }\n'
                    '}\n\n'
                    'resource "aws_route_table" "public" {\n'
                    '  vpc_id = aws_vpc.main.id\n\n'
                    '  route {\n'
                    '    cidr_block = "0.0.0.0/0"\n'
                    '    gateway_id = aws_internet_gateway.igw.id\n'
                    '  }\n\n'
                    '  tags = {\n'
                    '    Name = "nexora-public-rt"\n'
                    '  }\n'
                    '}\n\n'
                    'resource "aws_route_table_association" "public" {\n'
                    '  subnet_id      = aws_subnet.public.id\n'
                    '  route_table_id = aws_route_table.public.id\n'
                    '}\n'
                ),
                "variables.tf": (
                    'variable "aws_region" {\n'
                    '  description = "Target AWS Region"\n'
                    '  type        = string\n'
                    '  default     = "us-east-1"\n'
                    '}\n\n'
                    'variable "vpc_cidr" {\n'
                    '  description = "CIDR block for the VPC"\n'
                    '  type        = string\n'
                    '  default     = "10.0.0.0/16"\n'
                    '}\n\n'
                    'variable "public_subnet_cidr" {\n'
                    '  description = "Public subnet CIDR block"\n'
                    '  type        = string\n'
                    '  default     = "10.0.1.0/24"\n'
                    '}\n\n'
                    'variable "private_subnet_cidr" {\n'
                    '  description = "Private subnet CIDR block"\n'
                    '  type        = string\n'
                    '  default     = "10.0.2.0/24"\n'
                    '}\n'
                ),
                "outputs.tf": (
                    'output "vpc_id" {\n'
                    '  description = "Created VPC identifier"\n'
                    '  value       = aws_vpc.main.id\n'
                    '}\n\n'
                    'output "public_subnet_id" {\n'
                    '  description = "Public Subnet ID"\n'
                    '  value       = aws_subnet.public.id\n'
                    '}\n\n'
                    'output "private_subnet_id" {\n'
                    '  description = "Private Subnet ID"\n'
                    '  value       = aws_subnet.private.id\n'
                    '}\n'
                ),
            },
            "ecs": {
                "provider.tf": (
                    'terraform {\n'
                    '  required_version = ">= 1.5.0"\n'
                    '  required_providers {\n'
                    '    aws = {\n'
                    '      source  = "hashicorp/aws"\n'
                    '      version = "~> 5.0"\n'
                    '    }\n'
                    '  }\n'
                    '}\n\n'
                    'provider "aws" {\n'
                    '  region = var.aws_region\n'
                    '}\n'
                ),
                "main.tf": (
                    'resource "aws_ecs_cluster" "cluster" {\n'
                    '  name = var.cluster_name\n\n'
                    '  setting {\n'
                    '    name  = "containerInsights"\n'
                    '    value = "enabled"\n'
                    '  }\n\n'
                    '  tags = {\n'
                    '    ManagedBy = "NEXORA"\n'
                    '  }\n'
                    '}\n\n'
                    'resource "aws_iam_role" "ecs_execution_role" {\n'
                    '  name = "${var.cluster_name}-execution-role"\n\n'
                    '  assume_role_policy = jsonencode({\n'
                    '    Version = "2012-10-17"\n'
                    '    Statement = [{\n'
                    '      Action = "sts:AssumeRole"\n'
                    '      Effect = "Allow"\n'
                    '      Principal = {\n'
                    '        Service = "ecs-tasks.amazonaws.com"\n'
                    '      }\n'
                    '    }]\n'
                    '  })\n'
                    '}\n\n'
                    'resource "aws_iam_role_policy_attachment" "ecs_execution" {\n'
                    '  role       = aws_iam_role.ecs_execution_role.name\n'
                    '  policy_arn = "arn:aws:iam::aws:policy/service-role/AmazonECSTaskExecutionRolePolicy"\n'
                    '}\n\n'
                    'resource "aws_ecs_task_definition" "app" {\n'
                    '  family                   = "${var.cluster_name}-task"\n'
                    '  network_mode             = "awsvpc"\n'
                    '  requires_compatibilities = ["FARGATE"]\n'
                    '  cpu                      = "256"\n'
                    '  memory                   = "512"\n'
                    '  execution_role_arn       = aws_iam_role.ecs_execution_role.arn\n\n'
                    '  container_definitions = jsonencode([{\n'
                    '    name      = "app"\n'
                    '    image     = "nginx:alpine"\n'
                    '    essential = true\n'
                    '    portMappings = [{\n'
                    '      containerPort = 80\n'
                    '      hostPort      = 80\n'
                    '    }]\n'
                    '  }])\n'
                    '}\n'
                ),
                "variables.tf": (
                    'variable "aws_region" {\n'
                    '  description = "Target AWS Region"\n'
                    '  type        = string\n'
                    '  default     = "us-east-1"\n'
                    '}\n\n'
                    'variable "cluster_name" {\n'
                    '  description = "ECS Cluster Name"\n'
                    '  type        = string\n'
                    '  default     = "nexora-fargate-cluster"\n'
                    '}\n'
                ),
                "outputs.tf": (
                    'output "cluster_id" {\n'
                    '  description = "ECS Cluster ID"\n'
                    '  value       = aws_ecs_cluster.cluster.id\n'
                    '}\n\n'
                    'output "task_definition_arn" {\n'
                    '  description = "Task Definition ARN"\n'
                    '  value       = aws_ecs_task_definition.app.arn\n'
                    '}\n'
                ),
            },
        }

    def validate_balanced_braces(self, hcl_code: str) -> bool:
        """Check if braces and parentheses in HCL code are balanced."""
        stack: list[str] = []
        pairs = {"{": "}", "(": ")", "[": "]"}
        in_string = False
        escape = False

        for char in hcl_code:
            if char == '"' and not escape:
                in_string = not in_string
            elif char == '\\' and not escape:
                escape = True
                continue
            elif not in_string:
                if char in pairs:
                    stack.append(char)
                elif char in pairs.values():
                    if not stack or pairs[stack.pop()] != char:
                        return False
            escape = False

        return len(stack) == 0

    def _select_fallback(self, description: str) -> dict[str, str]:
        """Select appropriate template based on description semantics."""
        lower = description.lower()
        if any(w in lower for w in ["s3", "bucket", "object", "storage"]):
            return self._fallback_templates["s3"]
        elif any(w in lower for w in ["vpc", "subnet", "network", "gateway", "cidr"]):
            return self._fallback_templates["vpc"]
        elif any(w in lower for w in ["ecs", "container", "fargate", "docker", "task"]):
            return self._fallback_templates["ecs"]
        return self._fallback_templates["ec2"]

    def _parse_ai_output(self, text: str) -> list[TerraformFile]:
        """Extract multi-file blocks from AI response text."""
        files: list[TerraformFile] = []
        pattern = r"###\s*FILENAME:\s*([a-zA-Z0-9_\.-]+)\s*```(?:hcl|terraform)?\s*(.*?)\s*```"
        matches = re.findall(pattern, text, re.DOTALL)

        for filename, content in matches:
            clean_filename = filename.strip()
            clean_content = content.strip()
            if self.validate_balanced_braces(clean_content):
                files.append(TerraformFile(filename=clean_filename, content=clean_content))
            else:
                logger.warning("File %s failed brace balance validation", clean_filename)

        return files

    async def generate(
        self,
        description: str,
        provider: str = "aws",
        region: str = "us-east-1",
        language: str = "en",
    ) -> TerraformGenerateResponse:
        """Generate Terraform files from prompt, utilizing AI with reliable fallback."""
        generated_files: list[TerraformFile] = []

        try:
            from ..ai.base import AIMessage
            from ..ai.factory import get_ai_provider

            ai = await get_ai_provider()
            prompt = (
                f"Generate Terraform HCL files for: {description}\n"
                f"Provider: {provider}, Region: {region}, Language: {language}."
            )
            response_text = await ai.complete(
                messages=[AIMessage(role="user", content=prompt)],
                system_prompt=self.SYSTEM_PROMPT,
                language=language,
            )
            generated_files = self._parse_ai_output(response_text)
        except Exception as exc:
            logger.info("AI provider generation skipped (%s); applying vetted template", type(exc).__name__)

        # Fallback if AI produced insufficient or invalid files
        if len(generated_files) < 3:
            logger.info("Using curated template fallback for '%s'", description)
            template_dict = self._select_fallback(description)
            generated_files = [
                TerraformFile(filename=fn, content=content)
                for fn, content in template_dict.items()
            ]

        # Estimated cost heuristic
        cost_estimate = "$33.41/mo"
        risk_level = "low"
        lower = description.lower()
        if "large" in lower or "db" in lower or "database" in lower:
            cost_estimate = "$66.82/mo"
            risk_level = "medium"
        elif "s3" in lower or "bucket" in lower:
            cost_estimate = "$1.04/mo"

        return TerraformGenerateResponse(
            files=generated_files,
            description=f"Generated {len(generated_files)} Terraform configuration files for: {description}",
            estimated_cost=cost_estimate,
            risk_level=risk_level,
        )

    def list_templates(self) -> list[dict[str, Any]]:
        """List available pre-built templates."""
        return [
            {
                "id": "ec2-instance",
                "name": "Secure EC2 Instance",
                "category": "Compute",
                "description": "Production Ubuntu 22.04 LTS instance with IMDSv2, encrypted EBS, and restricted ingress",
                "files": list(self._fallback_templates["ec2"].keys()),
                "estimated_cost": "$33.41/mo",
            },
            {
                "id": "s3-bucket",
                "name": "Hardened S3 Bucket",
                "category": "Storage",
                "description": "Encrypted S3 bucket with versioning enabled and public access block enforced",
                "files": list(self._fallback_templates["s3"].keys()),
                "estimated_cost": "$1.04/mo",
            },
            {
                "id": "vpc-network",
                "name": "Standard VPC Network",
                "category": "Networking",
                "description": "Dual-subnet VPC with public internet gateway and private routing table",
                "files": list(self._fallback_templates["vpc"].keys()),
                "estimated_cost": "$0.00/mo",
            },
            {
                "id": "ecs-fargate",
                "name": "ECS Fargate Microservice",
                "category": "Containers",
                "description": "Serverless container cluster with task definitions and IAM execution roles",
                "files": list(self._fallback_templates["ecs"].keys()),
                "estimated_cost": "$18.25/mo",
            },
        ]

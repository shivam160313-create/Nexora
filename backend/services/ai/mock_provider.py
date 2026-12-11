"""Complete Mock AI Provider for NEXORA.

Simulates realistic cloud infrastructure conversational responses in English,
Hindi, and Hinglish with streaming token delays and tool call triggers.
"""

from __future__ import annotations

import asyncio
import re
from typing import Any, AsyncIterator, Optional

from .base import AIMessage, AIProvider, AIStreamChunk


class MockAIProvider(AIProvider):
    """Production-grade mock provider offering realistic cloud infrastructure responses."""

    provider_name: str = "mock"
    is_mock: bool = True

    def __init__(self, settings: Optional[Any] = None, delay_per_word: float = 0.03) -> None:
        """Initialize mock provider with configurable streaming delay.

        Args:
            settings: Optional application settings object.
            delay_per_word: Delay in seconds per word streamed (default: 0.03s).
        """
        self.settings = settings
        if settings is not None and hasattr(settings, "MOCK_AI_DELAY_SECONDS"):
            self.delay_per_word = float(settings.MOCK_AI_DELAY_SECONDS)
        else:
            self.delay_per_word = delay_per_word

        self._responses_library = self._build_responses_library()

    async def health_check(self) -> bool:
        """Mock AI provider is always healthy."""
        return True

    def _detect_language(self, text: str, requested_language: str = "en") -> str:
        """Detect language if auto or return validated language code."""
        lang = (requested_language or "en").lower().strip()
        if lang in ("hi", "hindi"):
            return "hi"
        if lang in ("hinglish", "hi-en"):
            return "hinglish"
        if lang == "en":
            # Check for Devanagari characters
            if re.search(r"[\u0900-\u097F]", text):
                return "hi"
            # Check for common Hinglish words
            hinglish_markers = [
                "karo", "banao", "dikhao", "kya", "hai", "mujhe", "chahiye",
                "kitna", "lagega", "hatao", "rok", "do", "kaise", "samjhao"
            ]
            words = text.lower().split()
            if any(marker in words for marker in hinglish_markers):
                return "hinglish"
            return "en"
        return "en"

    def _select_scenario(self, user_message: str) -> dict[str, Any]:
        """Select the most appropriate mock response scenario based on message keywords."""
        msg = user_message.lower()

        # Action: Stop / Terminate
        if any(w in msg for w in ["stop", "halt", "pause", "rok", "band karo"]):
            if any(w in msg for w in ["ec2", "instance", "server"]):
                return self._responses_library["ec2_stop"]

        # Action: Delete / Destroy
        if any(w in msg for w in ["delete", "destroy", "remove", "hatao", "khatam"]):
            if any(w in msg for w in ["s3", "bucket"]):
                return self._responses_library["s3_delete"]
            if any(w in msg for w in ["ec2", "instance"]):
                return self._responses_library["ec2_terminate"]

        # Action: Create / Launch (HIGH RISK trigger)
        if any(w in msg for w in ["create", "launch", "spin up", "banao", "start", "shuru"]):
            if any(w in msg for w in ["ec2", "instance", "virtual machine", "vm", "server"]):
                return self._responses_library["ec2_create"]
            if any(w in msg for w in ["s3", "bucket", "storage"]):
                return self._responses_library["s3_create"]

        # Deploy / Terraform Plan
        if any(w in msg for w in ["deploy", "apply", "plan", "dry run", "provision"]):
            return self._responses_library["terraform_plan"]

        # Terraform Code Generation / HCL
        if any(w in msg for w in ["terraform", "hcl", "iac", "module", "code banao"]):
            return self._responses_library["terraform_generate"]

        # Cost / Billing / Price
        if any(w in msg for w in ["cost", "price", "billing", "estimate", "budget", "kharcha", "kitna lagega", "daam"]):
            if any(w in msg for w in ["trend", "history", "pichle", "mahine", "forecast"]):
                return self._responses_library["cost_trends"]
            return self._responses_library["cost_estimate"]

        # Security / Vulnerability / Scan
        if any(w in msg for w in ["security", "scan", "vulnerability", "audit", "checkov", "cve", "suraksha", "khatra"]):
            return self._responses_library["security_scan"]

        # Monitoring / CloudWatch / Metrics
        if any(w in msg for w in ["metric", "cpu", "memory", "cloudwatch", "ram", "utilization", "nigrani", "load"]):
            return self._responses_library["cloudwatch_metrics"]

        # IAM Roles / Policies
        if any(w in msg for w in ["iam", "role", "policy", "permission", "access key", "adhikar"]):
            return self._responses_library["iam_roles"]

        # Architecture / Explanation
        if any(w in msg for w in ["architecture", "explain", "samjhao", "kaise kaam karta hai", "best practice", "vpc"]):
            return self._responses_library["architecture_explain"]

        # Disaster Recovery / Backup
        if any(w in msg for w in ["disaster recovery", "dr", "backup", "rpo", "rto", "failover"]):
            return self._responses_library["disaster_recovery"]

        # List / Describe EC2
        if any(w in msg for w in ["ec2", "instance", "server"]):
            return self._responses_library["ec2_list"]

        # List / Describe S3
        if any(w in msg for w in ["s3", "bucket"]):
            return self._responses_library["s3_list"]

        # Fallback General Cloud Assistant
        return self._responses_library["general_cloud"]

    async def complete(
        self,
        messages: list[AIMessage],
        system_prompt: str,
        language: str = "en",
    ) -> str:
        """Generate a complete mock response without streaming delays."""
        user_text = ""
        for msg in reversed(messages):
            if msg.role == "user":
                user_text = msg.content
                break

        lang = self._detect_language(user_text, language)
        scenario = self._select_scenario(user_text)
        content = scenario["text"].get(lang, scenario["text"]["en"])
        banner = "[Mock AI Mode] "
        return f"{banner}{content}"

    async def stream_chat(
        self,
        messages: list[AIMessage],
        system_prompt: str,
        tools: Optional[list[dict[str, Any]]] = None,
        language: str = "en",
    ) -> AsyncIterator[AIStreamChunk]:
        """Stream simulated cloud infrastructure response token by token."""
        user_text = ""
        for msg in reversed(messages):
            if msg.role == "user":
                user_text = msg.content
                break

        lang = self._detect_language(user_text, language)
        scenario = self._select_scenario(user_text)

        # Check if this scenario triggers a simulated tool call
        tool_call = scenario.get("tool_call")
        if tool_call and tools:
            # Emit tool invocation chunk if tool exists in allowed tools
            allowed_names = [t.get("function", {}).get("name") or t.get("name") for t in tools]
            if tool_call["name"] in allowed_names:
                yield AIStreamChunk(
                    text="",
                    is_final=False,
                    tool_call=tool_call,
                    metadata={"provider": "mock", "intent": scenario.get("intent", "tool_call")},
                )

        banner = "[Mock AI Mode] "
        full_text = banner + scenario["text"].get(lang, scenario["text"]["en"])

        # Token-by-token streaming (splitting by words with spacing preserved)
        words = full_text.split(" ")
        for i, word in enumerate(words):
            chunk_text = word if i == 0 else " " + word
            is_last = i == len(words) - 1
            yield AIStreamChunk(
                text=chunk_text,
                is_final=is_last,
                metadata={"provider": "mock", "language": lang},
            )
            if self.delay_per_word > 0:
                await asyncio.sleep(self.delay_per_word)

    def _build_responses_library(self) -> dict[str, dict[str, Any]]:
        """Construct the 16+ realistic cloud infrastructure scenario templates."""
        return {
            # Scenario 1: EC2 List
            "ec2_list": {
                "intent": "list_resources",
                "tool_call": {
                    "name": "list_ec2_instances",
                    "arguments": {"region": "us-east-1", "status": "running"},
                },
                "text": {
                    "en": (
                        "I scanned your AWS account in `us-east-1`. Here are your active EC2 instances:\n\n"
                        "| Instance ID | Name | Type | State | Private IP | Public IP |\n"
                        "|---|---|---|---|---|---|\n"
                        "| `i-0a89f72b9c1d3e4f5` | `nexora-api-gateway` | t3.medium | Running | 10.0.1.45 | 54.210.88.19 |\n"
                        "| `i-0b33c11d4e5f6a7b8` | `nexora-worker-pool-1` | c6i.large | Running | 10.0.2.112 | - |\n"
                        "| `i-0c99a22e8f1d2c3b4` | `nexora-cache-redis` | r6g.large | Running | 10.0.3.204 | - |\n\n"
                        "All instances are reporting healthy status checks (2/2 passed). Would you like to view CloudWatch metrics or stop an instance?"
                    ),
                    "hi": (
                        "मैंने `us-east-1` में आपके AWS खाते को स्कैन किया है। आपके सक्रिय EC2 इंस्टैंस की सूची निम्न है:\n\n"
                        "| इंस्टैंस ID | नाम | प्रकार | स्थिति | प्राइवेट IP |\n"
                        "|---|---|---|---|---|\n"
                        "| `i-0a89f72b9c1d3e4f5` | `nexora-api-gateway` | t3.medium | Running | 10.0.1.45 |\n"
                        "| `i-0b33c11d4e5f6a7b8` | `nexora-worker-pool-1` | c6i.large | Running | 10.0.2.112 |\n\n"
                        "सभी इंस्टैंस स्वस्थ हैं (2/2 स्वास्थ्य जांच सफल)। क्या आप विस्तृत मेट्रिक्स देखना चाहते हैं?"
                    ),
                    "hinglish": (
                        "Maine `us-east-1` region me aapke AWS account ko scan kiya. Active EC2 instances yeh rahe:\n\n"
                        "- **`i-0a89f72b9c1d3e4f5`** (`nexora-api-gateway`): `t3.medium`, Running, IP: `10.0.1.45`\n"
                        "- **`i-0b33c11d4e5f6a7b8`** (`nexora-worker-pool-1`): `c6i.large`, Running, IP: `10.0.2.112`\n\n"
                        "Sabhi instances 2/2 status check pass kar rahe hain. Kya aap inka CPU utilization ya metrics check karna chahte hain?"
                    ),
                },
            },

            # Scenario 2: EC2 Create (HIGH RISK)
            "ec2_create": {
                "intent": "create_resource",
                "tool_call": {
                    "name": "create_ec2_instance",
                    "arguments": {
                        "instance_type": "t3.medium",
                        "name": "nexora-prod-worker",
                        "region": "us-east-1",
                    },
                },
                "text": {
                    "en": (
                        "⚠️ **HIGH RISK ACTION DETECTED**: You requested the launch of a new EC2 instance (`t3.medium`).\n\n"
                        "This operation will provision computing resources and incur recurring AWS billing charges (~$30.37/month on-demand).\n\n"
                        "**Proposed Configuration:**\n"
                        "- Instance Type: `t3.medium` (2 vCPU, 4 GiB Memory)\n"
                        "- AMI: Amazon Linux 2023 (`ami-0c55b159cbfafe1f0`)\n"
                        "- Subnet: `subnet-09f1a23e` (Private App Subnet)\n"
                        "- Security Group: `sg-01a2b3c4` (Allow port 443 internal)\n\n"
                        "Human approval is required before execution. Please review the action plan and approve."
                    ),
                    "hi": (
                        "⚠️ **उच्च जोखिम वाला कार्य**: आपने नया EC2 इंस्टैंस (`t3.medium`) शुरू करने का अनुरोध किया है।\n\n"
                        "यह कार्य क्लाउड रिसोर्स बनाएगा और AWS बिलिंग (~$30.37/माह) जोड़ेगा।\n"
                        "सुरक्षा नीतियों के तहत इस क्रिया को निष्पादित करने से पहले मानव अनुमोदन (Approval) अनिवार्य है।"
                    ),
                    "hinglish": (
                        "⚠️ **HIGH RISK ACTION**: Aapne naya EC2 instance (`t3.medium`) launch karne ki request ki hai.\n\n"
                        "Isse monthly AWS bill me lagbhag ~$30.37/month add hoga. Policy ke mutabiq is operation ke liye explicit human approval zaroori hai. Kripya niche diye gaye plan ko approve karein."
                    ),
                },
            },

            # Scenario 3: EC2 Stop (HIGH RISK)
            "ec2_stop": {
                "intent": "stop_resource",
                "tool_call": {
                    "name": "stop_ec2_instance",
                    "arguments": {"instance_id": "i-0a89f72b9c1d3e4f5"},
                },
                "text": {
                    "en": (
                        "⚠️ **HIGH RISK ACTION**: Stopping EC2 instance `i-0a89f72b9c1d3e4f5` (`nexora-api-gateway`).\n\n"
                        "Halting this instance will immediately disrupt incoming API traffic routing through this gateway.\n"
                        "Do you wish to proceed? An approval request has been generated."
                    ),
                    "hi": (
                        "⚠️ **उच्च जोखिम चेतावनी**: EC2 इंस्टैंस `i-0a89f72b9c1d3e4f5` को बंद किया जा रहा है।\n"
                        "इससे इस गेटवे के माध्यम से आने वाला सारा API ट्रैफ़िक तुरंत रुक जाएगा। कृपया पुष्टि करें।"
                    ),
                    "hinglish": (
                        "⚠️ **HIGH RISK ACTION**: EC2 instance `i-0a89f72b9c1d3e4f5` ko stop kiya ja raha hai.\n"
                        "Isse active API gateway band ho jayega aur live traffic interrupt hoga. Kripya approval token ke sath confirm karein."
                    ),
                },
            },

            # Scenario 4: EC2 Terminate (CRITICAL RISK)
            "ec2_terminate": {
                "intent": "delete_resource",
                "tool_call": {
                    "name": "stop_ec2_instance",
                    "arguments": {"instance_id": "i-0a89f72b9c1d3e4f5", "force": True},
                },
                "text": {
                    "en": (
                        "🚨 **CRITICAL RISK ACTION**: Permanent termination of instance `i-0a89f72b9c1d3e4f5`.\n"
                        "Root EBS volumes not marked with `DeleteOnTermination=false` will be permanently erased. Strict 2-step verification is required."
                    ),
                    "hi": (
                        "🚨 **गंभीर जोखिम**: इंस्टैंस `i-0a89f72b9c1d3e4f5` को स्थायी रूप से नष्ट किया जा रहा है। सारा डेटा हमेशा के लिए मिट जाएगा।"
                    ),
                    "hinglish": (
                        "🚨 **CRITICAL RISK**: Instance `i-0a89f72b9c1d3e4f5` ko terminate kiya ja raha hai. Sara root data permanently delete ho jayega."
                    ),
                },
            },

            # Scenario 5: S3 List
            "s3_list": {
                "intent": "list_resources",
                "tool_call": {
                    "name": "list_s3_buckets",
                    "arguments": {},
                },
                "text": {
                    "en": (
                        "Retrieved 4 S3 buckets in your AWS environment:\n\n"
                        "1. `nexora-prod-assets-2026` — Region: `us-east-1` | Versioning: Enabled | Encryption: KMS\n"
                        "2. `nexora-terraform-state-backend` — Region: `us-east-1` | Versioning: Enabled | Encryption: AES256\n"
                        "3. `nexora-cloudwatch-archive-logs` — Region: `us-west-2` | Versioning: Disabled | Encryption: AES256\n"
                        "4. `nexora-public-cdn-origin` — Region: `us-east-1` | Versioning: Enabled | Public Access Block: Enabled\n\n"
                        "All buckets enforce TLS 1.2+ in bucket policies."
                    ),
                    "hi": (
                        "आपके AWS परिवेश में 4 S3 बकेट्स प्राप्त हुए हैं:\n\n"
                        "1. `nexora-prod-assets-2026` — वर्शनिंग: सक्रिय | एन्क्रिप्शन: KMS\n"
                        "2. `nexora-terraform-state-backend` — वर्शनिंग: सक्रिय | एन्क्रिप्शन: AES256\n"
                        "3. `nexora-cloudwatch-archive-logs` — लॉग संग्रहण बकेट\n"
                        "सभी बकेट सुरक्षित कॉन्फ़िगरेशन के साथ चल रहे हैं।"
                    ),
                    "hinglish": (
                        "Aapke AWS account me 4 S3 buckets mile hain:\n\n"
                        "- `nexora-prod-assets-2026` (KMS encryption ON, Versioning ON)\n"
                        "- `nexora-terraform-state-backend` (Terraform state lock bucket)\n"
                        "- `nexora-cloudwatch-archive-logs` (Logs archive)\n"
                        "- `nexora-public-cdn-origin` (CDN assets)\n\n"
                        "Sabhi buckets me server-side encryption enabled hai."
                    ),
                },
            },

            # Scenario 6: S3 Create (MEDIUM RISK)
            "s3_create": {
                "intent": "create_resource",
                "tool_call": {
                    "name": "create_s3_bucket",
                    "arguments": {
                        "bucket_name": "nexora-data-lake-raw",
                        "region": "us-east-1",
                        "versioning": True,
                    },
                },
                "text": {
                    "en": (
                        "Initiating creation of S3 bucket `nexora-data-lake-raw` in `us-east-1`.\n\n"
                        "Applying Zero-Touch Cloud security baselines:\n"
                        "✓ SSE-S3 AES-256 Default Encryption\n"
                        "✓ S3 Block Public Access (all 4 settings enabled)\n"
                        "✓ Bucket Object Versioning enabled\n"
                        "✓ Enforce HTTPS requests via Bucket Policy"
                    ),
                    "hi": (
                        "`us-east-1` में `nexora-data-lake-raw` S3 बकेट बनाया जा रहा है।\n"
                        "डिफ़ॉल्ट सुरक्षा मानक लागू किए गए हैं: AES-256 एन्क्रिप्शन और सार्वजनिक पहुँच अवरुद्ध।"
                    ),
                    "hinglish": (
                        "`nexora-data-lake-raw` S3 bucket create kiya ja raha hai.\n"
                        "Zero-Touch security standards ke according Encryption aur Block Public Access automatically enable kar diya gaya hai."
                    ),
                },
            },

            # Scenario 7: S3 Delete (CRITICAL RISK)
            "s3_delete": {
                "intent": "delete_resource",
                "tool_call": {
                    "name": "delete_s3_bucket",
                    "arguments": {"bucket_name": "nexora-public-cdn-origin", "confirm": True},
                },
                "text": {
                    "en": (
                        "🚨 **CRITICAL RISK ACTION**: Deletion of S3 Bucket `nexora-public-cdn-origin`.\n\n"
                        "This will permanently delete the bucket and all stored objects. Data cannot be recovered.\n"
                        "Approval and explicit confirmation token are required."
                    ),
                    "hi": (
                        "🚨 **गंभीर जोखिम चेतावनी**: S3 बकेट `nexora-public-cdn-origin` को नष्ट किया जा रहा है।\n"
                        "यह क्रिया अपरिवर्तनीय है। सभी ऑब्जेक्ट्स स्थायी रूप से हटा दिए जाएंगे।"
                    ),
                    "hinglish": (
                        "🚨 **CRITICAL ACTION**: S3 bucket `nexora-public-cdn-origin` ko delete karne ki request aayi hai.\n"
                        "Is action se sara data permanently delete ho jayega. Human approval mandatory hai."
                    ),
                },
            },

            # Scenario 8: Terraform Generate
            "terraform_generate": {
                "intent": "terraform_generate",
                "tool_call": {
                    "name": "generate_terraform",
                    "arguments": {"description": "production vpc with public and private subnets"},
                },
                "text": {
                    "en": (
                        "Here is the modular, production-ready Terraform HCL configuration for your infrastructure:\n\n"
                        "```hcl\n"
                        "# main.tf - AWS Production VPC & Core Infrastructure\n"
                        "terraform {\n"
                        "  required_version = \">= 1.6.0\"\n"
                        "  required_providers {\n"
                        "    aws = {\n"
                        "      source  = \"hashicorp/aws\"\n"
                        "      version = \"~> 5.30\"\n"
                        "    }\n"
                        "  }\n"
                        "}\n\n"
                        "provider \"aws\" {\n"
                        "  region = var.aws_region\n"
                        "  default_tags {\n"
                        "    tags = {\n"
                        "      Environment = \"production\"\n"
                        "      ManagedBy   = \"NEXORA-AI\"\n"
                        "      Project     = \"ZeroTouchCloud\"\n"
                        "    }\n"
                        "  }\n"
                        "}\n\n"
                        "resource \"aws_vpc\" \"main\" {\n"
                        "  cidr_block           = \"10.0.0.0/16\"\n"
                        "  enable_dns_support   = true\n"
                        "  enable_dns_hostnames = true\n"
                        "  tags = { Name = \"nexora-production-vpc\" }\n"
                        "}\n\n"
                        "resource \"aws_subnet\" \"public_1\" {\n"
                        "  vpc_id                  = aws_vpc.main.id\n"
                        "  cidr_block              = \"10.0.1.0/24\"\n"
                        "  availability_zone       = \"us-east-1a\"\n"
                        "  map_public_ip_on_launch = false\n"
                        "  tags = { Name = \"nexora-pub-1a\" }\n"
                        "}\n"
                        "```\n\n"
                        "Would you like me to validate this HCL with Checkov security rules or generate a plan preview?"
                    ),
                    "hi": (
                        "आपके इंफ्रास्ट्रक्चर के लिए उत्पादन-स्तरीय Terraform HCL कोड जनरेट किया गया है:\n\n"
                        "```hcl\n"
                        "resource \"aws_vpc\" \"main\" {\n"
                        "  cidr_block           = \"10.0.0.0/16\"\n"
                        "  enable_dns_support   = true\n"
                        "  enable_dns_hostnames = true\n"
                        "  tags = { Name = \"nexora-production-vpc\" }\n"
                        "}\n"
                        "```\n\n"
                        "क्या आप इस कोड की सुरक्षा जांच (Security Scan) चलाना चाहते हैं?"
                    ),
                    "hinglish": (
                        "Yeh raha aapka production-ready Terraform HCL module:\n\n"
                        "```hcl\n"
                        "resource \"aws_vpc\" \"main\" {\n"
                        "  cidr_block           = \"10.0.0.0/16\"\n"
                        "  enable_dns_support   = true\n"
                        "  enable_dns_hostnames = true\n"
                        "  tags = { Name = \"nexora-production-vpc\" }\n"
                        "}\n"
                        "```\n\n"
                        "Isko `terraform plan` ya security scan karne ke liye batayein."
                    ),
                },
            },

            # Scenario 9: Terraform Plan / Deploy
            "terraform_plan": {
                "intent": "deploy_infrastructure",
                "tool_call": {
                    "name": "plan_terraform",
                    "arguments": {"hcl_code": "resource \"aws_vpc\" \"main\" {}"},
                },
                "text": {
                    "en": (
                        "Simulating `terraform plan` execution against target AWS workspace:\n\n"
                        "```text\n"
                        "Terraform used the selected providers to generate the following execution plan.\n"
                        "Resource actions are indicated with the following symbols:\n"
                        "  + create\n\n"
                        "Terraform will perform the following actions:\n\n"
                        "  # aws_vpc.main will be created\n"
                        "  + resource \"aws_vpc\" \"main\" {\n"
                        "      + cidr_block           = \"10.0.0.0/16\"\n"
                        "      + enable_dns_hostnames = true\n"
                        "      + enable_dns_support   = true\n"
                        "      + id                   = (known after apply)\n"
                        "    }\n\n"
                        "Plan: 1 to add, 0 to change, 0 to destroy.\n"
                        "```\n\n"
                        "Zero-touch validation passed with 0 breaking drift issues."
                    ),
                    "hi": (
                        "टेराफॉर्म प्लान का पूर्वावलोकन तैयार है:\n\n"
                        "`Plan: 1 to add, 0 to change, 0 to destroy.`\n"
                        "कोई विनाशकारी बदलाव (Drift) नहीं पाया गया है। लागू करने के लिए तैयार।"
                    ),
                    "hinglish": (
                        "`terraform plan` ka dry run successful raha:\n\n"
                        "**Plan Summary**: 1 to add, 0 to change, 0 to destroy.\n"
                        "VPC configuration safe hai aur koi breaking drift detect nahi hua."
                    ),
                },
            },

            # Scenario 10: Cost Estimate
            "cost_estimate": {
                "intent": "estimate_cost",
                "tool_call": {
                    "name": "estimate_resource_cost",
                    "arguments": {"description": "EC2 t3.medium + 100GB EBS + ALB + NAT Gateway"},
                },
                "text": {
                    "en": (
                        "Monthly AWS Infrastructure Cost Estimate for the proposed architecture:\n\n"
                        "| Service Component | Spec / Sizing | Unit Cost | Est. Monthly Cost |\n"
                        "|---|---|---|---|\n"
                        "| Amazon EC2 | 2x `t3.medium` (US East) | $0.0416/hr | $60.74 |\n"
                        "| Amazon EBS | 200 GB gp3 Provisioned | $0.08/GB-mo | $16.00 |\n"
                        "| Application Load Balancer | 1 ALB + 1.2 LCU/hr | $0.0225/hr + LCU | $22.45 |\n"
                        "| AWS NAT Gateway | 1 Gateway (730 hrs) | $0.045/hr | $32.85 |\n"
                        "| Amazon CloudWatch | 10 Metrics + 5GB Logs | Included / Usage | $5.50 |\n"
                        "| **TOTAL ESTIMATED** | | | **$137.54 / month** |\n\n"
                        "💡 *Optimization Tip*: Switching EC2 instances to 1-Year Savings Plans or ARM-based `t4g.medium` can reduce costs by 32% (~$19.40/month savings)."
                    ),
                    "hi": (
                        "प्रस्तावित आर्किटेक्चर के लिए अनुमानित मासिक लागत विवरण:\n\n"
                        "- 2x EC2 `t3.medium`: $60.74/माह\n"
                        "- EBS gp3 स्टोरेज (200GB): $16.00/माह\n"
                        "- Application Load Balancer: $22.45/माह\n"
                        "- NAT Gateway: $32.85/माह\n"
                        "- **कुल अनुमानित लागत**: **$137.54 / माह**\n\n"
                        "💡 *सुझाव*: Savings Plan से आप 32% लागत बचा सकते हैं।"
                    ),
                    "hinglish": (
                        "Aapke architecture ka estimated monthly AWS bill:\n\n"
                        "- **EC2 (`t3.medium` x 2)**: $60.74/mo\n"
                        "- **EBS gp3 (200 GB)**: $16.00/mo\n"
                        "- **ALB (Load Balancer)**: $22.45/mo\n"
                        "- **NAT Gateway**: $32.85/mo\n"
                        "- **CloudWatch Logs**: $5.50/mo\n"
                        "👉 **Total Monthly Cost**: **$137.54 / month**\n\n"
                        "💡 *Savings Tip*: Agar `t4g.medium` (Graviton ARM) use karein toh ~$19/month save ho sakta hai."
                    ),
                },
            },

            # Scenario 11: Cost Trends
            "cost_trends": {
                "intent": "cost_trends",
                "tool_call": {
                    "name": "get_cost_trends",
                    "arguments": {"months": 6},
                },
                "text": {
                    "en": (
                        "Historical Cost Trends (Past 6 Months):\n\n"
                        "- **May 2026**: $890.12\n"
                        "- **June 2026**: $940.40 (+5.6%)\n"
                        "- **July 2026**: $1,020.15 (+8.4%)\n"
                        "- **August 2026**: $980.20 (-3.9%)\n"
                        "- **September 2026**: $1,150.30 (+17.3% ⚠️ Anomaly: unattached EBS volumes)\n"
                        "- **October 2026 (Current)**: $1,040.00 (Projected: $1,080.00)\n\n"
                        "Detected 3 idle snapshots and 2 unattached gp2 volumes costing ~$45/month."
                    ),
                    "hi": (
                        "पिछले 6 महीनों का लागत विश्लेषण:\n"
                        "सितंबर माह में अनअटैच्ड EBS वॉल्यूम के कारण 17.3% की असामान्य वृद्धि दर्ज की गई। 3 निष्क्रिय स्नैपशॉट हटाने से ~$45/माह की बचत हो सकती है।"
                    ),
                    "hinglish": (
                        "Pichle 6 months ke spending trends:\n"
                        "September me +17.3% spike dekha gaya tha unattached EBS volumes ki wajah se. 3 unattached volumes clean karne se ~$45/mo direct savings hogi."
                    ),
                },
            },

            # Scenario 12: Security Scan
            "security_scan": {
                "intent": "security_scan",
                "tool_call": {
                    "name": "scan_terraform_security",
                    "arguments": {"hcl_code": "resource \"aws_security_group\" \"allow_all\" {}"},
                },
                "text": {
                    "en": (
                        "Completed automated security scan against CIS AWS Benchmark & Checkov rules:\n\n"
                        "**Scan Results: 4 Passed, 1 High, 1 Medium**\n\n"
                        "🔴 **HIGH**: `CKV_AWS_260` - Security Group ingress rule permits unrestricted SSH access (`0.0.0.0/0:22`).\n"
                        "- *Remediation*: Restrict SSH ingress to internal corporate VPN CIDR or use AWS Systems Manager (SSM) Session Manager.\n\n"
                        "🟡 **MEDIUM**: `CKV_AWS_20` - S3 bucket `nexora-cloudwatch-archive-logs` lacks Object Versioning.\n"
                        "- *Remediation*: Enable versioning to guard against accidental deletion or ransomware overwrite.\n\n"
                        "🟢 **PASSED**: `CKV_AWS_19` (S3 Default Encryption), `CKV_AWS_144` (TLS 1.2 Enforced), `CKV_AWS_135` (EBS Encryption)."
                    ),
                    "hi": (
                        "CIS AWS और Checkov सुरक्षा नियमों द्वारा स्कैन पूर्ण:\n\n"
                        "🔴 **उच्च जोखिम (HIGH)**: SSH पोर्ट 22 को इंटरनेट (`0.0.0.0/0`) के लिए खुला छोड़ा गया है। इसे तुरंत सीमित करें।\n"
                        "🟡 **मध्यम (MEDIUM)**: S3 लॉग बकेट में ऑब्जेक्ट वर्शनिंग बंद है।\n"
                        "सुरक्षा स्कोर: 82/100."
                    ),
                    "hinglish": (
                        "Security scan complete: **1 High, 1 Medium** issues detected!\n\n"
                        "🔴 **HIGH ISSUE**: SSH Port 22 poore internet (`0.0.0.0/0`) ke liye open hai (`CKV_AWS_260`). Isko VPN IP tak restrict karein ya AWS SSM use karein.\n"
                        "🟡 **MEDIUM**: S3 bucket versioning disabled hai.\n"
                        "Security score: 82/100."
                    ),
                },
            },

            # Scenario 13: CloudWatch Metrics
            "cloudwatch_metrics": {
                "intent": "monitor_resources",
                "tool_call": {
                    "name": "get_cloudwatch_metrics",
                    "arguments": {"resource_id": "i-0a89f72b9c1d3e4f5", "period": 300},
                },
                "text": {
                    "en": (
                        "CloudWatch Telemetry Summary for `i-0a89f72b9c1d3e4f5` (Last 1 hour):\n\n"
                        "- **CPU Utilization**: Average 23.4% | Max Peak 41.2%\n"
                        "- **Memory Utilization**: 58.6% (2.34 GB / 4.0 GB)\n"
                        "- **Network In / Out**: 14.2 MB/s / 28.7 MB/s\n"
                        "- **EBS Read/Write IOPS**: 140 IOPS (gp3 baseline 3000)\n"
                        "- **Status Check Failed**: 0 (System OK)\n\n"
                        "Workload is operating well within optimal performance thresholds."
                    ),
                    "hi": (
                        "CloudWatch मेट्रिक्स सारांश (पिछला 1 घंटा):\n"
                        "- **CPU उपयोग**: औसत 23.4% | अधिकतम 41.2%\n"
                        "- **मेमोरी**: 58.6%\n"
                        "- सिस्टम स्थिति: सामान्य और स्वस्थ (Healthy)।"
                    ),
                    "hinglish": (
                        "CloudWatch metrics report for instance `i-0a89f72b9c1d3e4f5`:\n"
                        "- **CPU Usage**: Average 23.4%, Peak 41.2%\n"
                        "- **Memory Usage**: 58.6%\n"
                        "- **Health**: 2/2 status checks healthy.\n"
                        "Koi performance bottleneck nahi hai."
                    ),
                },
            },

            # Scenario 14: IAM Roles
            "iam_roles": {
                "intent": "list_resources",
                "tool_call": {
                    "name": "list_iam_roles",
                    "arguments": {"max_items": 10},
                },
                "text": {
                    "en": (
                        "Enumerated IAM Roles in account:\n\n"
                        "1. `NexoraEC2WorkloadRole` — Trust: `ec2.amazonaws.com` | Attached: `AmazonSSMManagedInstanceCore`, `CloudWatchAgentServerPolicy`\n"
                        "2. `NexoraDeploymentPipelineRole` — Trust: `oidc.eks.amazonaws.com` | Least-privilege Terraform apply policies\n"
                        "3. `NexoraLambdaThumbnailProcessor` — Trust: `lambda.amazonaws.com` | S3 read/write scoped to asset bucket\n\n"
                        "No wildcard `AdministratorAccess` bindings detected on service roles."
                    ),
                    "hi": (
                        "IAM रोल्स की सूची:\n"
                        "1. `NexoraEC2WorkloadRole` (SSM और CloudWatch अनुमतियाँ)\n"
                        "2. `NexoraDeploymentPipelineRole` (कम से कम विशेषाधिकार नीति)\n"
                        "सभी रोल्स Least-Privilege सिद्धांतों का पालन करते हैं।"
                    ),
                    "hinglish": (
                        "Account ke active IAM roles:\n"
                        "1. `NexoraEC2WorkloadRole`: SSM aur CloudWatch logs ke liye configured hai.\n"
                        "2. `NexoraDeploymentPipelineRole`: Scoped CI/CD deployments ke liye.\n"
                        "Kisi bhi service role me overly permissive `*:*` access nahi mila."
                    ),
                },
            },

            # Scenario 15: Architecture Explanation
            "architecture_explain": {
                "intent": "explain_concept",
                "text": {
                    "en": (
                        "**AWS High-Availability Multi-Tier Architecture Overview**:\n\n"
                        "1. **Public Edge**: Amazon Route 53 DNS + AWS CloudFront CDN terminates TLS at the edge with AWS WAF protecting against DDoS/OWASP Top 10.\n"
                        "2. **Ingress Tier**: Public subnets host Application Load Balancers (ALB) across 2 Availability Zones.\n"
                        "3. **Compute Tier**: Private subnets host Auto Scaling Groups of EC2 instances with no public IPs, accessible only via AWS Systems Manager.\n"
                        "4. **Database Tier**: Multi-AZ Amazon Aurora PostgreSQL cluster in isolated database subnets with automated read replicas and KMS encryption."
                    ),
                    "hi": (
                        "**AWS उच्च-उपलब्धता आर्किटेक्चर का विवरण**:\n\n"
                        "1. **सार्वजनिक टियर**: Route 53, CloudFront और Application Load Balancer.\n"
                        "2. **कंप्यूट टियर**: निजी सबनेट्स में EC2 ऑटो स्केलिंग ग्रुप्स (कोई सार्वजनिक IP नहीं)।\n"
                        "3. **डेटाबेस टियर**: मल्टी-AZ Amazon Aurora डेटाबेस जो अलग डेटाबेस सबनेट में सुरक्षित है।"
                    ),
                    "hinglish": (
                        "**Production-grade AWS Architecture design**:\n\n"
                        "1. **Public Edge**: Route 53 + CloudFront CDN + AWS WAF.\n"
                        "2. **App Tier**: Private Subnets me Auto-Scaling EC2 instances, jo direct internet se expose nahi hain.\n"
                        "3. **Data Tier**: Isolated DB subnets me Multi-AZ Aurora DB with automated backups."
                    ),
                },
            },

            # Scenario 16: Disaster Recovery
            "disaster_recovery": {
                "intent": "explain_concept",
                "text": {
                    "en": (
                        "**Disaster Recovery (DR) Strategy (Pilot Light / Warm Standby)**:\n\n"
                        "- **Primary Region**: `us-east-1` (Active)\n"
                        "- **Secondary Region**: `us-west-2` (Standby)\n"
                        "- **RPO (Recovery Point Objective)**: < 15 minutes (Cross-region Aurora replication + S3 Cross-Region Replication CRR)\n"
                        "- **RTO (Recovery Time Objective)**: < 30 minutes (Automated Route 53 health check failover to warm standby ECS/EC2 instances)"
                    ),
                    "hi": (
                        "**आपदा पुनर्प्राप्ति (DR) रणनीति**:\n"
                        "- प्राथमिक क्षेत्र: `us-east-1` | द्वितीयक क्षेत्र: `us-west-2`\n"
                        "- RPO: < 15 मिनट (क्रॉस-रीजन डेटा रेप्लिकेशन)\n"
                        "- RTO: < 30 मिनट (स्वचालित रूट 53 फेलओवर)"
                    ),
                    "hinglish": (
                        "**Disaster Recovery (DR) Plan**:\n"
                        "- **Primary Region**: `us-east-1`, **Secondary Region**: `us-west-2`\n"
                        "- **RPO**: < 15 mins (Cross-region replication)\n"
                        "- **RTO**: < 30 mins (Route 53 automated DNS failover)."
                    ),
                },
            },

            # Scenario 17: General Cloud Assistant
            "general_cloud": {
                "intent": "general_question",
                "text": {
                    "en": (
                        "Hello! I am **NEXORA**, your AI-powered cloud infrastructure assistant.\n\n"
                        "I can assist you with:\n"
                        "- ☁️ **AWS Resource Management**: Inspect, provision, and control EC2, S3, IAM, and VPC resources\n"
                        "- 🏗️ **Infrastructure as Code**: Author, validate, and plan Terraform HCL configurations\n"
                        "- 💰 **Cost Optimization**: Estimate monthly expenses and identify waste\n"
                        "- 🛡️ **Security Compliance**: Checkov CIS benchmark audits and vulnerability analysis\n\n"
                        "How can I help you optimize your cloud infrastructure today?"
                    ),
                    "hi": (
                        "नमस्ते! मैं **NEXORA** हूँ, आपका AI-संचालित क्लाउड इंफ्रास्ट्रक्चर सहायक।\n\n"
                        "मैं निम्न कार्यों में आपकी मदद कर सकता हूँ:\n"
                        "- ☁️ AWS रिसोर्स प्रबंधन (EC2, S3, IAM, VPC)\n"
                        "- 🏗️ टेराफॉर्म (Terraform HCL) कोड जनरेशन और सत्यापन\n"
                        "- 💰 क्लाउड लागत अनुमान और बचत सुझाव\n"
                        "- 🛡️ सुरक्षा स्कैन और अनुपालन ऑडिट\n\n"
                        "आज मैं आपके क्लाउड इंफ्रास्ट्रक्चर में कैसे मदद करूँ?"
                    ),
                    "hinglish": (
                        "Namaste! Main **NEXORA** hu, aapka AI cloud infrastructure assistant.\n\n"
                        "Aap mujhse:\n"
                        "- AWS EC2, S3, IAM resources list ya manage karwa sakte hain\n"
                        "- Production-ready Terraform HCL code generate karwa sakte hain\n"
                        "- Monthly cloud costs aur savings estimate kar sakte hain\n"
                        "- Infrastructure ki security scan (Checkov) run karwa sakte hain\n\n"
                        "Bataiye, aaj kis resource ya task par kaam karein?"
                    ),
                },
            },
        }

"""Intent Classifier for NEXORA Workflow Engine.

Fast, zero-latency rule and keyword-based classification supporting
English, Hindi (Devanagari), and Hinglish (Latin transliteration).
"""

from __future__ import annotations

import re
from typing import ClassVar


class IntentClassifier:
    """Classifies user queries into discrete operational intents without external AI latency."""

    INTENTS: ClassVar[list[str]] = [
        "list_resources",
        "create_resource",
        "delete_resource",
        "deploy_infrastructure",
        "estimate_cost",
        "security_scan",
        "terraform_generate",
        "explain_concept",
        "monitor_resources",
        "general_question",
    ]

    def __init__(self) -> None:
        self._patterns = self._compile_intent_patterns()

    def _compile_intent_patterns(self) -> list[tuple[str, re.Pattern[str]]]:
        """Compile regex patterns ordered by priority (destructive / specific first)."""
        rules: list[tuple[str, list[str]]] = [
            # 1. Delete / Destroy / Terminate (Critical intent)
            (
                "delete_resource",
                [
                    r"\b(delete|destroy|terminate|remove|drop|tear down)\b",
                    r"हटाओ|डिलीट|नष्ट|मिटाओ|खत्म|समाप्त",
                    r"\b(hatao|delete\s+karo|destroy\s+karo|rok\s+do|band\s+karo|khatam\s+karo)\b",
                ],
            ),
            # 2. Deploy / Apply / Plan
            (
                "deploy_infrastructure",
                [
                    r"\b(deploy|apply|provision|rollout|run\s+plan|terraform\s+apply)\b",
                    r"तैनात|लागू\s+करो|डेप्लॉय",
                    r"\b(deploy\s+karo|apply\s+karo|chalayein|lagao|chala\s+do)\b",
                ],
            ),
            # 3. Create / Launch (High intent)
            (
                "create_resource",
                [
                    r"\b(create|launch|spin\s+up|start\s+instance|make\s+bucket|new\s+ec2|new\s+s3|provision)\b",
                    r"बनाओ|शुरू|नया|लॉन्च|तैयार\s+करो",
                    r"\b(banao|create\s+karo|launch\s+karo|spin\s+up\s+karo|start\s+karo|naya\s+instance)\b",
                ],
            ),
            # 4. Security Scan / Vulnerability
            (
                "security_scan",
                [
                    r"\b(security|scan|vulnerability|audit|checkov|cve|compliance|cis\s+benchmark)\b",
                    r"सुरक्षा|जांच|कमजोरी|खतरा|ऑडिट",
                    r"\b(security\s+scan|khatra|suraksha|vulnerability|audit\s+karo|checkov)\b",
                ],
            ),
            # 5. Cost / Billing / Estimation
            (
                "estimate_cost",
                [
                    r"\b(cost|price|billing|budget|estimate|spend|expense|pricing|calculator)\b",
                    r"लागत|खर्च|कीमत|बिल|बजट|दाम",
                    r"\b(kharcha|kitna\s+lagega|daam|cost\s+kitna|paisa|billing\s+estimate)\b",
                ],
            ),
            # 6. Terraform Generation / HCL
            (
                "terraform_generate",
                [
                    r"\b(terraform|hcl|iac|module|tf\s+code|tf\s+file|terraform\s+script)\b",
                    r"टेराफॉर्म|आईऐसी",
                    r"\b(terraform\s+code|hcl\s+file|tf\s+banao|iac\s+code)\b",
                ],
            ),
            # 7. Monitoring / CloudWatch / Metrics
            (
                "monitor_resources",
                [
                    r"\b(metric|metrics|cpu|memory|cloudwatch|utilization|performance|ram|latency|telemetry)\b",
                    r"निगरानी|मेट्रिक्स|स्वास्थ्य|प्रदर्शन",
                    r"\b(cpu\s+usage|memory\s+load|cloudwatch\s+data|nigrani|health\s+check)\b",
                ],
            ),
            # 8. List / Enumerate Resources
            (
                "list_resources",
                [
                    r"\b(list|show|get|find|view|display|enumerate|inventory|instances|buckets|roles)\b",
                    r"सूची|दिखाओ|दिखाइए|बताओ|क्या\s+है",
                    r"\b(list\s+karo|dikhao|batao|kya\s+kya\s+hai|dekhna\s+hai|instances\s+list)\b",
                ],
            ),
            # 9. Explain Concept / Architecture
            (
                "explain_concept",
                [
                    r"\b(explain|what\s+is|how\s+does|how\s+to|why|difference\s+between|architecture|guide)\b",
                    r"समझाओ|क्या\s+है|कैसे\s+काम\s+करता\s+है|बताएं",
                    r"\b(samjhao|kya\s+hota\s+hai|kaise\s+kaam\s+karta\s+hai|kya\s+difference\s+hai|explain\s+karo)\b",
                ],
            ),
        ]

        compiled = []
        for intent, patterns in rules:
            combined = "|".join(f"(?:{p})" for p in patterns)
            compiled.append((intent, re.compile(combined, re.IGNORECASE)))
        return compiled

    def classify(self, message: str, language: str = "en") -> str:
        """Classify message string into an intent.

        Args:
            message: Raw text from user prompt.
            language: Language hint ('en', 'hi', 'hinglish').

        Returns:
            One of the strings defined in INTENTS.
        """
        clean_msg = message.strip()
        if not clean_msg:
            return "general_question"

        for intent, pattern in self._patterns:
            if pattern.search(clean_msg):
                return intent

        return "general_question"

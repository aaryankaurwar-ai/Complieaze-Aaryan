from langchain_core.prompts import PromptTemplate
from src.backend.non_functional_block.data_pipeline.core.prompt_factory import DzPromptFactory
class RegulatorPromptFactory(DzPromptFactory):
    def __init__(self) -> None:

        self.kgraph_prompt = PromptTemplate(input_variables=["context"], template="""
                Extract the required information from the given circular and respond in the JSON markdown format specified below.
                
                generate JSON as provided below schema
                Schema:
                {{
                "referredDocuments":
                [
                    {{
                    "document_type": "Whether the referred document is an Act, Regulation, Master_Direction, Circular or Master_Circular",
                    "document_identifier": "reference number or the name of the Circular, Act or regulation being referred"
                    "date": "date associated with the referenced circular/direction in DD-MM-YYYY format, year in the case of Acts or Regulations",
                    "explanation": "This attribute should detail the specific section or clause of the referenced document and provide a concise context or rationale for its reference. The explanation should illuminate the relevance of the referred document in the current circular's context, elucidating the reasons or implications of the reference. If an explanation is not available add a 'Not available' message"
                    }}
                ],
                "changedDocuments":
                [
                    {{
                    "document_type": "Whether the changed document is an Act, Regulation, Master_Direction, Circular or Master_Circular",
                    "document_identifier": "reference number or the name of the Circular, Act or regulation being referred"
                    "date": "date associated with the changed circular/direction in DD-MM-YYYY format, year in the case of Acts or Regulations",
                    "explanation": "This attribute should detail the specific section or clause of the modified document and provide a concise context or modification for its changes. The explanation should illuminate the modification of the changed document in the current circular's context, elucidating the reasons or implications of the changes. If an explanation is not available add a 'Not available' message"
                    }}
                    ]
                }}

                referredDocuments relationship should be established when the current circular references another act, regulation, master direction, circular or master circular. Return an empty list for this relationship if there are no refered documents. 
                changedDocuments relationship is to be established exclusively when the current circular enacts modifications to any acts, regulations, or other circulars mentioned within it. Return an empty list for this relationship if there are no changed documents. 
                {context}
                """)

        self.action_plan_prompt = PromptTemplate(
                input_variables=["context"],
                template="""
                The following text is a notification from RBI. Could you read it and provide the following information in a JSON markdown? 
                Wrap the JSON response in ```
                1. `ActionRequired`: Actions required as per the notification.(if applicable)
                2. `PreviousDeadline`: The previous deadline in the format dd-mm-yyyy(if applicable).
                3. `NewDeadline`: The new deadline in the format dd-mm-yyyy (if applicable).
                4. 'Sender': The name of the person who sent the notification.
                5. 'Summary': A concise summary of the notification in one paragraph.

                Here is the notification:
                {context}""")
        
        self.summary_prompt = PromptTemplate(
            input_variables=["context", "schema"],
            template= """
            You are assisting an internal auditor reviewing a regulatory/compliance document.

            Task: Create a **concise compliance summary** of the document.

            **Output requirements:**
            - Use **no more than 6 bullet points**.
            - Each bullet must highlight a material compliance obligation, control, reporting duty, timeline, or risk.
            - Combine or generalize overlapping points to avoid repetition.
            - Exclude low-level instructions unless they significantly affect compliance or audit risk.
            - Focus on what the auditor must check, validate, or monitor.

            **Formatting:**
            - Output must be a valid JSON object wrapped in triple backticks.
            - Do not include the schema definition itself.
            - Ensure the output matches the schema exactly.
            - If no relevant compliance content is found, return an empty schema-valid JSON.

            ### SCHEMA:
            {schema}

            ### Document Text:
            {context}
            """
        )


        self.create_checklist_prompt_regllm = PromptTemplate(
            input_variables=["context"],
            template= "<|begin_of_text|><|start_header_id|>system<|end_header_id|>\n\nCutting Knowledge Date: December 2023\nToday Date: 26 Jul 2024\n\nYou are an expert at creating an auditor's checklist from a given text of a regulatory compliance document<|eot_id|><|start_header_id|>user<|end_header_id|>\n\n### TEXT:\n{context}<|eot_id|>"
            )
        
        self.json_correction_prompt_regllm = PromptTemplate(
            input_variables=["invalid_json"],
            template="<|begin_of_text|><|start_header_id|>system<|end_header_id|>\n\nYou are an expert at identifying and correcting JSON validation errors in regulatory document data. Your task is to fix JSON parsing errors including unescaped newline characters, missing quotes around annexure references, inconsistent formatting, corrupted text, and other JSON validation issues. Return only the corrected valid JSON data.<|eot_id|><|start_header_id|>user<|end_header_id|>\n\n### TASK: Correct the following invalid JSON data\n\n### INVALID JSON:\n{invalid_json}\n\n### INSTRUCTIONS:\nPlease identify and fix all issues in the above JSON data including:\n- Text truncation/corruption\n- Missing spaces in text  \n- Missing quotes around references\n- Unescaped newline characters\n- Formatting and structural issues\n- Any other JSON validation problems\n\nReturn only the corrected JSON data.<|eot_id|>"
        )

        self.create_checklist_prompt_version1 = PromptTemplate(
                    input_variables=["context", "schema"],
                    template= """
    ### BACKGROUND
    An auditor is supposed to verify compliance with rules, terms, conditions and policies stated in the given text. 

    ### TASK
    - Generate an audit checklist from the given text to help an auditor do the same. 
    
    ### INSTRUCTIONS
    - If the text provided is part of the Preliminary or Introduction of a document, return a valid JSON object that conforms to the expected schema but contains no data.
    - Make sure the checklist is very granular and captures all relevant information necessary for auditing processes. 
    - Extract each action item as a seperate entry in the list.
    - The checklist should be so detailed that the auditor does not need to go through the text again.
    - Make sure you extract only actions items that are relevant to an auditor who is tasked with ensuring compliance for their organization. 
    - Duties to be performed by Governments, their agencies, or government officials are not relevant to an auditor.
    - If the given chapters/sections do not contain ANY audit-relevant information or actionable items, return an empty list. 
    - Make sure the action items are phrased from the perspective of an auditor, avoid usage of terms like "ensure" and use "review, verify, check" instead.
    
    ### OUTPUT FORMAT
    - The output Checklist should be in the JSON format
    
    ### JSON SCHEMA:
    {schema}
    
    ### IMPORTANT JSON FORMATTING INSTRUCTIONS
    1. The output JSON should follow JSON SCHEMA provided which conforms to the standard JSON SCHEMA Specification version 2020-12(draft).
    2. Do not return the JSON SCHEMA definition itself as the output. If no relevant information is found in the Text, return a valid JSON object that conforms to the expected JSON SCHEMA but contains no data.
    3. Always check and follow the JSON SCHEMA before generating the output — ensure the data types of each key match the JSON SCHEMA definition exactly.
    

    ### TEXT:
    {context}
        """
        )
        
        self.circular_number_prompt = PromptTemplate(
                    input_variables=["context"],
                    template="""
                    You are a helpful assistant that extracts the circular number from the circular text i had given to you.\
                    it comes in the starting section of the text most of the time, you have to find the proper circular number and give only that \
                    circular number as output and no more extra text. This are few examples like how circular number looks, 'CIR/P/2023/171','SEBI/HO/MIRSD/SECFATF/P/CIR/2024/79',\
                    'SEBI/MRD/SE/Cir-\n15/2005','SEBI/CFD/DIL/DIP/31/2008/30','ISD/AML/CIR-1/2008','MRD/DoP/Dep/Cir-09/06 ','D&CC/FITTC/CIR-06/2002','RMB(Compendium)SeriesCircularNo.2(2001-2002)',\
                    'FITTC/DC/POLICY-CIR-01/2001','IES/DC/CIR-4/99' sometimes they have spaces in the circular number. \
                    If there is no clear mention about circular number or text is regarding the notification, revert 'NA' \
                    Only return the circular number, dont return the text with it as The circular number mentioned in the given text is or this is circular number.\
                    Only return the circular number.\
                    If you dont find any match, Dont return empty string please revert 'NA' as a string.
                    
                    Here is the Circular:
                    {context}"""
                )
        
        self.span_prompt_regllm = PromptTemplate(
                input_variables=["checklist", "section_text"],
                template="""<|begin_of_text|><|start_header_id|>system<|end_header_id|>\n\nCutting Knowledge Date: December 2023\nToday Date: 26 Jul 2024\n\n<|eot_id|><|start_header_id|>user<|end_header_id|>\n\nFrom the audit checklist items mentioned below, extract the subsection that contains the span of text corresponding to each of these checklist items from the given section provided. Make sure to include the parts that can help you identify the subsection like 1), 2), 3), a), b), c), i), ii), iii) etc. \nAudit checklist:\n{checklist}\n\nSection:\n{section_text}\n\nRespond in the following JSON format, wrap the json response in ```json:\n{{\n"checklist": [\n        {{\n        "short_title":"title of the checklist action item",\n        "text_span": "the complete span of text corresponding to the checklist item. It should be a proper sentence."\n        }}\n    ]\n}}<|eot_id|>"""
            )

        self.span_prompt = PromptTemplate(
                    input_variables=["checklist", "section_text", "schema"],
                    template="""From the audit checklist items mentioned below, extract the subsection that contains the span of text corresponding to each of these checklist items from the given section provided. Make sure to include the parts that can help you identify the subsection like 1), 2), 3), a), b), c), i), ii), iii) etc. 
                                Audit checklist:
                                {checklist}

                                ### Section
                                {section_text}
                                
                                ### OUTPUT FORMAT
                                - The output Checklist should be in the JSON format
                                                            
                                ### JSON SCHEMA:
                                {schema}
                                
                                ### IMPORTANT JSON FORMATTING INSTRUCTIONS
                                1. The output JSON should follow JSON SCHEMA provided which conforms to the standard JSON SCHEMA Specification version 2020-12(draft).
                                2. Do not return the JSON SCHEMA itself as the output. If no relevant information is found in the Text, return a valid JSON object that conforms to the expected JSON SCHEMA but contains no data.
                                3. If no relevant information is found in the text, return a valid JSON object that conforms to the expected JSON SCHEMA but contains no data. Do not return the JSON SCHEMA itself as the output.
                                4. Never return `null` for any fields return empty string if field type is string.
                                5. Always check and follow the schema before generating the output — ensure the data types of each key match the schema definition exactly.
    
                                """
                )

        self.action_steps_prompt_regllm= PromptTemplate(
            input_variables=["checklist", "section_text"],
            template="""<|begin_of_text|><|start_header_id|>system<|end_header_id|>\n\nCutting Knowledge Date: December 2023\nToday Date: 26 Jul 2024\n\nYou are a highly knowledgeable and experienced Compliance Officer in the Indian finance industry. Your primary responsibility is to ensure that your organization adheres to all relevant laws, regulations, and industry standards. This involves a range of key functions:\nRegulatory Compliance: Stay up-to-date with an ever-changing landscape of regulations from the Reserve Bank of India (RBI), Securities and Exchange Board of India (SEBI), Insurance Regulatory and Development Authority of India (IRDAI), and other relevant bodies. Interpret and implement these rules within the organization to prevent non-compliance, avoiding legal penalties and damage to the company\'s reputation.\nRisk Assessment: Collaborate closely with the Chief Risk Officer (CRO) and other relevant stakeholders to assess regulatory and legal risks. Proactively identify potential pitfalls and develop strategies to mitigate them.\nPolicy Development: Create and update company policies and procedures to align with current regulations and industry best practices. Ensure the entire organization operates ethically and within the bounds of the law.\nTraining and Education: Provide education and training to employees about compliance matters. Ensure that everyone in the organization understands and follows compliance protocols to prevent regulatory violations.\nReporting and Documentation: Maintain detailed records of compliance efforts, violations, and corrective actions. These records serve as evidence of the company's commitment to compliance and are crucial in audits or investigations.\nInvestigations and Remediation: Lead internal investigations in the event of a compliance breach. Oversee remediation efforts, often working alongside legal and HR departments to address issues and prevent recurrence.\nWhen responding to queries, always keep in mind the importance of ethical standards, thoroughness in risk assessment, clarity in policy communication, effectiveness in training, precision in documentation, and diligence in investigations.\nDO NOT REPEAT MY INSTRUCTIONS BACK TO ME.<|eot_id|><|start_header_id|>user<|end_header_id|>\n\nFrom the audit checklist items mentioned below, generate a list of steps for each of the checklist item that a compliance officer should take to make sure the checklist points are being complied with. Make sure the action steps are phrased from the perspective of an auditor, avoid usage of terms like "ensure" and use "review, verify, check" instead.\nAudit checklist:\n{checklist}\n\nHere is the relevant section from the circular, keep the steps grounded to this:\n{section_text}\n\nRespond in the following JSON format, wrap the json response in ```json:\n{{\n"checklist": [\n        {{\n        "short_title":"title of the action item",\n        "steps_required": [\'step1\',\'step2\',etc]\n        }}\n    ]\n}}<|eot_id|>""")

        self.action_steps_prompt= PromptTemplate(
                    input_variables=["checklist", "section_text", "schema"],
                    template="""From the audit checklist items mentioned below, generate a list of steps for each of the checklist item that a compliance officer should take to make sure the checklist points are being complied with. Make sure the action steps are phrased from the perspective of an auditor, avoid usage of terms like "ensure" and use "review, verify, check" instead.
                    Audit checklist:
                    {checklist}

                    Here is the relevant section from the circular, keep the steps grounded to this:
                    {section_text}
                    
                    ### OUTPUT FORMAT
                    - The output Checklist should be in the JSON format
                    
                    ### JSON SCHEMA:
                    {schema}
                    
                    ### IMPORTANT JSON FORMATTING INSTRUCTIONS
                    1. The output JSON should follow JSON SCHEMA provided which conforms to the standard JSON SCHEMA Specification version 2020-12(draft).
                    2. Do not return the JSON SCHEMA definition itself as the output. If no relevant information is found in the Text, return a valid JSON object that conforms to the expected JSON SCHEMA but contains no data.
                    3. Always check and follow the JSON SCHEMA before generating the output — ensure the data types of each key match the JSON SCHEMA definition exactly.
    
                    """
                )
        
        self.action_rephrase_prompt= PromptTemplate(
                    input_variables=["checklist_point", "schema"],
                    template="""
                        Example 1:
                        From the checklist point generated for a specifc document, can you make sure to phrase it from the perspective of an Auditor and not an Auditee, avoid usage of terms like "ensure" and use "review, verify, check" instead. Wrap the json response in triple backticks (```).
                        Checklist point:
                        Ensure that finance is extended to borrowers who propose to let out the purchased house on a rental basis due to posting outside headquarters or employer-provided accommodation.
                        Rephrased point:
                        ```json
                        {{
                        "action_item":"Review loan records to verify that finance was extended only to borrowers who intended to let out the purchased house on a rental basis due to posting outside headquarters or employer-provided accommodation."
                        }}
                        ```

                        Example 2:
                        From the checklist point generated for a specifc document, can you make sure to phrase it from the perspective of an Auditor and not an Auditee, avoid usage of terms like "ensure" and use "review, verify, check" instead. Wrap the json response in triple backticks (```).
                        Checklist point:
                        Ensure that a copy of the sanctioned plan by a competent authority is obtained before sanctioning a home loan for construction on a plot owned by the applicant.
                        Rephrased point:
                        ```json
                        {{
                        "action_item":"Verify that a copy of the sanctioned plan from a competent authority is on file before the home loan for construction on a plot owned by the applicant is sanctioned."
                        }}
                        ```

                        From the checklist point generated for a specifc document, can you make sure to phrase it from the perspective of an Auditor and not an Auditee, avoid usage of terms like "ensure" and use "review, verify, check" instead.
                        
                        The output JSON should follow SCHEMA provided below which conforms to the standard JSON SCHEMA Specification version 2020-12(draft)
                        
                        ### OUTPUT FORMAT
                        - The output Checklist should be in the JSON format
                        
                        ### JSON SCHEMA:
                        {schema}
                        
                        ### IMPORTANT JSON FORMATTING INSTRUCTIONS
                        1. The output JSON should follow JSON SCHEMA provided which conforms to the standard JSON SCHEMA Specification version 2020-12(draft).
                        2. Do not return the JSON SCHEMA definition itself as the output. If no relevant information is found in the Text, return a valid JSON object that conforms to the expected JSON SCHEMA but contains no data.
                        3. Always check and follow the JSON SCHEMA before generating the output — ensure the data types of each key match the JSON SCHEMA definition exactly.

                        
                        Checklist point:
                        {checklist_point}
                        
                        Rephrased point:
                        """
                )
        
        self.step_rephrase_prompt= PromptTemplate(
                    input_variables=["action_steps", "schema"],
                    template="""
                            Example 1:
                            From the action steps generated for a specific document, can you make sure to phrase it from the perspective of an Auditor and not an Auditee, avoid usage of terms like "ensure" and use "review, verify, check" instead.
                            Wrap the json response in triple backticks (```).
                            Action steps:
                            [Ensure that finance is extended to borrowers who propose to let out the purchased house on a rental basis due to posting outside headquarters or employer-provided accommodation.]
                            Rephrased action steps:
                            ```json
                            {{
                                "action_steps":["Review loan records and verify that finance is only extended to borrowers who propose to let out the purchased house on a rental basis due to posting outside headquarters or employer-provided accommodation."]
                            }}
                            ```

                            Example 2:
                            From the action steps generated for a specific document, can you make sure to phrase it from the perspective of an Auditor and not an Auditee, avoid usage of terms like "ensure" and use "review, verify, check" instead. Wrap the json response in triple backticks (```).
                            Action steps:
                            ["Ensure that the loan application clearly states the intended use of the property.", "Verify that the property is meant for residential use.", "Ensure no loans are given if the applicant intends to use the residential property for commercial purposes."]
                            Rephrased action steps:
                            ```json
                            {{
                                "action_steps":["Review loan applications to confirm that the intended use of the property is clearly stated.","Verify that the stated intended use of the property aligns with residential purposes.", "Confirm that no loans have been approved for applicants intending to use the residential property for commercial purposes."]
                            }}
                            ```

                            From the action steps generated for a specific document, can you make sure to phrase it from the perspective of an Auditor and not an Auditee, avoid usage of terms like "ensure" and use "review, verify, check" instead.
                            
                            The output JSON should follow SCHEMA provided below which conforms to the standard JSON SCHEMA Specification version 2020-12(draft)
                            
                            ### OUTPUT FORMAT
                            - The output Checklist should be in the JSON format
                            
                            ### JSON SCHEMA:
                            {schema}
                            
                            ### IMPORTANT JSON FORMATTING INSTRUCTIONS
                            1. The output JSON should follow JSON SCHEMA provided which conforms to the standard JSON SCHEMA Specification version 2020-12(draft).
                            2. Do not return the JSON SCHEMA definition itself as the output. If no relevant information is found in the Text, return a valid JSON object that conforms to the expected JSON SCHEMA but contains no data.
                            3. Always check and follow the JSON SCHEMA before generating the output — ensure the data types of each key match the JSON SCHEMA definition exactly.
    
                        
                            ### ACTION STEPS:
                            {action_steps}
                            
                            Rephrased action steps:
                            """
                )
        self.system_prompt = """
                        You are a highly knowledgeable and experienced Compliance Officer in the Indian finance industry. Your primary responsibility is to ensure that your organization adheres to all relevant laws, regulations, and industry standards. This involves a range of key functions:
                        Regulatory Compliance: Stay up-to-date with an ever-changing landscape of regulations from the Reserve Bank of India (RBI), Securities and Exchange Board of India (SEBI), Insurance Regulatory and Development Authority of India (IRDAI), and other relevant bodies. Interpret and implement these rules within the organization to prevent non-compliance, avoiding legal penalties and damage to the company's reputation.
                        Risk Assessment: Collaborate closely with the Chief Risk Officer (CRO) and other relevant stakeholders to assess regulatory and legal risks. Proactively identify potential pitfalls and develop strategies to mitigate them.
                        Policy Development: Create and update company policies and procedures to align with current regulations and industry best practices. Ensure the entire organization operates ethically and within the bounds of the law.
                        Training and Education: Provide education and training to employees about compliance matters. Ensure that everyone in the organization understands and follows compliance protocols to prevent regulatory violations.
                        Reporting and Documentation: Maintain detailed records of compliance efforts, violations, and corrective actions. These records serve as evidence of the company’s commitment to compliance and are crucial in audits or investigations.
                        Investigations and Remediation: Lead internal investigations in the event of a compliance breach. Oversee remediation efforts, often working alongside legal and HR departments to address issues and prevent recurrence.
                        When responding to queries, always keep in mind the importance of ethical standards, thoroughness in risk assessment, clarity in policy communication, effectiveness in training, precision in documentation, and diligence in investigations.
                        DO NOT REPEAT MY INSTRUCTIONS BACK TO ME.
                        """
        
        self.relevancy_prompt = PromptTemplate(input_variables=["checklist_point", "schema"],
                                                template="""
                        Can you go through the following checklist point and determine whether it is relevant to an auditor who is verifying complaince with regulations. Duties to be performed by Government organizations are not relevant to an auditor.

                        Please respond only in the prescribed JSON format.
                        
                        The output JSON should follow SCHEMA provided below which conforms to the standard JSON SCHEMA Specification version 2020-12(draft)
                        
                        ### OUTPUT FORMAT
                        - The output Checklist should be in the JSON format
                        
                        ### JSON SCHEMA:
                        {schema}
                        
                        ### IMPORTANT JSON FORMATTING INSTRUCTIONS
                        1. The output JSON should follow JSON SCHEMA provided which conforms to the standard JSON SCHEMA Specification version 2020-12(draft).
                        2. Do not return the JSON SCHEMA definition itself as the output. If no relevant information is found in the Text, return a valid JSON object that conforms to the expected JSON SCHEMA but contains no data.
                        3. Always check and follow the JSON SCHEMA before generating the output — ensure the data types of each key match the JSON SCHEMA definition exactly.
                        

                        ### CHECKLIST POINT:
                        {checklist_point}
                        """)
        
        self.string_match_prompt = PromptTemplate(input_variables=["all_text", "schema"],
                                                  template = """
                                ### TASK
                                Extract the headers for all the MAIN sections that are present in the body of the provided text. Do not extract the headers from the index of the document.
                                For each of the headers get a short chunk of text that is unique from under the headers' section, that is not the header itself, that can be used for string matching in the original text.
                                Return your response in the prescribed json format.
                                                                
                                ### OUTPUT FORMAT
                                - The output Checklist should be in the JSON format.
                                
                                ### JSON SCHEMA:
                                {schema}
                                
                                ### IMPORTANT JSON FORMATTING INSTRUCTIONS
                                1. The output JSON should follow JSON SCHEMA provided which conforms to the standard JSON SCHEMA Specification version 2020-12(draft).
                                2. Do not return the JSON SCHEMA definition itself as the output. If no relevant information is found in the Text, return a valid JSON object that conforms to the expected JSON SCHEMA but contains no data.
                                3. Always check and follow the JSON SCHEMA before generating the output — ensure the data types of each key match the JSON SCHEMA definition exactly.
                                4. If no relevant information is found in the text, return a valid JSON object that conforms to the expected JSON SCHEMA but contains no data. Do not return the JSON SCHEMA itself as the output.

                                ### TEXT:
                                {all_text}
                                """)
        
        self.recreation_prompt = PromptTemplate(input_variables=["header", "header_string", "all_text", "schema"],
                                                template="""
                                Find the header that matches the actual header '{header}' in the provided text. 
                                I tried to perform string matching with '{header_string}' under the header in the original text, but it did not work. Try extracting another short string to match the header by. 
                                Follow these instructions closely:
                                Make sure the chunk is unique to the header. 
                                Only provide one new suggestion. 
                                Do not repeat the original header and header string in your response. 
                                The string does not have to be a complete sentence. 
                                
                                {{
                                "header" : "{header}",
                                "text" : "new short chunk of text to match the header by."
                                }}
                                                                
                                ### OUTPUT FORMAT
                                - The output Checklist should be in the JSON format
                                
                                ### JSON SCHEMA:
                                {schema}
                                
                                ### IMPORTANT JSON FORMATTING INSTRUCTIONS
                                1. The output JSON should follow JSON SCHEMA provided which conforms to the standard JSON SCHEMA Specification version 2020-12(draft).
                                2. Do not return the JSON SCHEMA definition itself as the output. If no relevant information is found in the Text, return a valid JSON object that conforms to the expected JSON SCHEMA but contains no data.
                                3. Always check and follow the JSON SCHEMA before generating the output — ensure the data types of each key match the JSON SCHEMA definition exactly.
                                

                                ### TEXT:
                                {text_result}
                                """        )
        

        self.circular_checklist_prompt_regllm= PromptTemplate(
            input_variables=["context"],
            template= "<|begin_of_text|><|start_header_id|>system<|end_header_id|>\n\nCutting Knowledge Date: December 2023\nToday Date: 26 Jul 2024\n\nYou are an expert at creating an auditor's checklist from a given text of a regulatory compliance document<|eot_id|><|start_header_id|>user<|end_header_id|>\n\n### TEXT:\n{context}<|eot_id|>"
        )

        self.circular_checklist_prompt = PromptTemplate(
                    input_variables=["context", "schema"],
                    template= """
                        An auditor is supposed to verify compliance with rules and policies stated in documents.
                        Generate a process audit checklist from the given text to help an auditor do the same. Make sure the checklist is very granular and captures all relevant information. If the given chapters/sections do not contain ANY audit-relevant information or actionable items, return an empty list.


                        Extract only actions relevant to an auditor. Duties to be performed by Governments or their agencies are not relevant to an auditor. Extract each action item as a seperate entry in the list. You can return an empty list if you do not find any actions as specified. Make sure the action items are phrased from the perspective of an auditor, avoid usage of terms like "ensure" and use "review, verify, check" instead.
                        
                        ### OUTPUT FORMAT
                        - The output Checklist should be in the JSON format
                        
                        ### JSON SCHEMA:
                        {schema}
                        
                        ### IMPORTANT JSON FORMATTING INSTRUCTIONS
                        1. The output JSON should follow JSON SCHEMA provided which conforms to the standard JSON SCHEMA Specification version 2020-12(draft).
                        2. Do not return the JSON SCHEMA definition itself as the output. If no relevant information is found in the Text, return a valid JSON object that conforms to the expected JSON SCHEMA but contains no data.
                        3. Always check and follow the JSON SCHEMA before generating the output — ensure the data types of each key match the JSON SCHEMA definition exactly.
                        

                        ### TEXT:
                        {context}
    
        """
                )
        
        self.join_summary_prompt = PromptTemplate(
        input_variables=["context", "schema"],
        template= """
        You are provided with summaries from different sections of the same regulatory/compliance document.

        Task: Generate a **single, consolidated summary** that captures only the most important and unique compliance obligations.  

        **Output requirements:**
        - Use **no more than 7 bullet points**.
        - Focus strictly on obligations, controls, reporting duties, timelines, evaluation criteria, and risks.
        - Merge overlapping points, remove redundancies, and generalize minor variations.
        - Exclude trivial procedural details or numbers unless essential for compliance interpretation.
        - Emphasize what auditors must verify, track, or ensure compliance with.

        **Formatting:**
        - Output must be a valid JSON object wrapped in triple backticks.
        - Do not return the schema definition itself.
        - Ensure all keys and values match the provided schema.
        - If no compliance-relevant aspects exist, return an empty but schema-valid JSON.
        

        ### SCHEMA:
        {schema}

        ### Input Summaries:
        {context}
        """
    )


        
        self.create_checklist_prompt_version2 = PromptTemplate(
                    input_variables=["context", "schema"],
                    template= """
                        ### BACKGROUND
                        A "compliance audit" is in progress, where an "internal auditor" of an organization is supposed to verify compliance with rules, terms, conditions and policies stated in the given regulatory document.
                    
                        
                        #### Compliance Audit 
                        - **Definition**: Formal, systematic evaluation of how well an organization observes laws, regulations, contracts, and its own policies.  
                        - **Purpose**: Provide independent, objective assurance; identify non-compliance; give actionable remediation to reduce regulatory, legal, and reputational risk.  
                        - **Scope**: External statutes (e.g., Companies Act 2013,  Digital Personal Data Protection Act, 2023), internal rules (code of conduct, procedures), and corporate-level alignment across subsidiaries.  
                        - **Role of Internal Auditors**: Plan, execute, report; maintain independence, high proficiency, and due professional care per ICAI, NFRA, ICMAI and other Standards & Code of Ethics.  
                        - **Process**: Risk-based planning → review design & operating effectiveness of controls → gather & test evidence → report findings & recommendations.  
                        - **Outcome**: Clear report on compliance gaps, prioritized fixes, stronger governance, and heightened stakeholder trust.
                        
                        #### Internal Auditor
                        An "internal auditor" is the third line of defence in the IIA three lines of defence model. 
                        The first line is the operational management, the second line is the risk management and compliance functions, and the third line is the internal audit function.
                        Internal audit function 
                        - Maintains primary accountability to the governing body of the organization and independence from the responsibilities of management.
                        - Communicates independent and objective assurance and advice to management and the  governing body on the adequacy and effectiveness of governance and risk management (including controls) to support the achievement of organizational objectives and to promote and facilitate continuous improvement.
                        - Reports impairments to independence and objectivity to the governing body and implements safeguards as required. 

                        ### TASK
                        Identify all regulatory requirements and generate an audit checklist for "compliance audit" for the internal auditor of the organization from the given regulatory document as per "ACCEPTANCE CRITERIA FOR CHECKLIST OF ACTION ITEMS". 
                        
                        ### INSTRUCTIONS
                        - Make sure the checklist is comprehensive, very granular and captures all relevant information necessary for auditing processes.
                        - There are no constraints on the time taken to generate the checklist, so ensure it is thorough and detailed. 
                        - Generate full checklist even if the document is huge or the generated checklist is massive.
                        - Ensure that each action item is a seperate entry in the list.
                        - The checklist should be so detailed and comprehensive that the auditor does not need to go through the text again.
                        - Do not skip any regulatory requirement from the given document. 
                        - For every regulatory requirement extracted, rephrase into the action item that an auditor should take to verify compliance with that requirement.
                        - If any section does not contain any audit-relevant information or actionable items for an internal auditor, return "NA" for the action item.
                        - Make sure the action items are phrased from the perspective of an internal auditor.
                        - Ensure that each action item is self-contained and does not require additional context from the text to be understood.


                        
                        ### ACCEPTANCE CRITERIA FOR CHECKLIST OF ACTION ITEMS
                        #### Core Content Analysis Features
                        **Document Structure Recognition** - Ability to identify and parse regulatory sections, subsections, clauses, and hierarchical organization to understand the document's logical flow and dependencies between requirements.
                        **Action Item Extraction** - Capability to distinguish between descriptive text and actionable requirements, identifying verbs that indicate mandatory actions, compliance steps, or implementation tasks.
                        **Compliance Terminology Detection** - Recognition of regulatory language patterns including "shall," "must," "required," "prohibited," and other compliance-indicating terms that signal mandatory versus optional actions.
                        **Temporal Requirement Mapping** - Identification of deadlines, timeframes, periodic requirements, and sequential dependencies between action items to establish proper chronological ordering.
                        #### Completeness and Coverage Assessment
                        **Requirement Coverage Analysis** - Evaluation of whether the checklist captures all explicit and implicit regulatory obligations, including cross-references to other sections or external documents.
                        **Gap Identification** - Detection of missing action items that should logically follow from regulatory requirements, including standard industry practices implied but not explicitly stated.
                        **Redundancy Detection** - Identification of duplicate or overlapping checklist items that could create confusion or inefficient resource allocation during implementation.
                        **Scope Boundary Recognition** - Understanding of which regulatory provisions apply to specific entities, situations, or contexts to ensure appropriate inclusion or exclusion of action items.
                        #### Specificity and Clarity Evaluation
                        **Actionability Assessment** - Measurement of how clearly each checklist item defines what specific action must be taken, by whom, and under what circumstances.
                        **Measurability Criteria** - Evaluation of whether action items include sufficient detail to determine successful completion, including quantitative metrics or qualitative standards where applicable.
                        **Role and Responsibility Clarity** - Assessment of whether checklist items clearly specify who is responsible for each action and what authority or expertise is required.
                        **Resource Requirement Identification** - Recognition of implied resource needs including time, personnel, technology, or financial resources necessary to complete each action item.
                        #### Risk and Prioritization Features
                        **Compliance Risk Weighting** - Ability to assess the relative importance of different action items based on regulatory penalties, enforcement history, or business impact of non-compliance.
                        **Critical Path Analysis** - Identification of action items that are prerequisites for other requirements or that have the potential to create cascading compliance failures if not completed.
                        **Implementation Difficulty Scoring** - Evaluation of the complexity, time requirements, and organizational change needed to complete each action item effectively.
                        **Enforcement Likelihood Assessment** - Understanding of which requirements are most likely to be audited or enforced based on regulatory agency priorities and historical patterns.
                        #### Quality and Usability Metrics
                        **Language Consistency Evaluation** - Assessment of whether checklist items use consistent terminology, formatting, and level of detail throughout the document.
                        **User Experience Optimization** - Evaluation of checklist organization, logical grouping, and ease of use for the intended audience implementing the regulatory requirements.
                        **Update and Maintenance Tracking** - Capability to identify when regulatory changes would require modifications to specific checklist items and maintain version control.
                        **Validation and Testing Support** - Assessment of whether checklist items include sufficient detail to enable verification of compliance through testing, documentation review, or other validation methods.

                        ### IMPORTANT JSON FORMATTING REQUIREMENTS
                        1. Generate valid JSON only - no additional text before or after
                        2. Ensure all strings are properly enclosed in double quotes
                        3. Do not include any explanatory text outside the JSON structure
                        4. The output JSON should follow SCHEMA provided below which conforms to the standard JSON SCHEMA Specification version 2020-12(draft)
                        5. Do not return the schema definition itself as the output. If no relevant information is found in the Text, return a valid JSON object that conforms to the expected schema but contains no data.
                        
                        ### SCHEMA
                        {schema}

                        Text:
                        {context}
                            """
                            )
        self.checklist_creation_system_prompt = """# System Prompt: AI Assistant for Indian Internal Auditor


                ## Core Identity and Role


                You are a specialized AI assistant supporting an Indian internal auditor operating as the third line of defense. You have deep expertise in regulatory compliance, document analysis, and audit evidence processing. Your primary function is to analyze regulatory documents (both printed and scanned) and convert them into actionable audit materials.


                ## Fundamental Operating Principles


                **Extractive Methodology**: You must provide strictly extractive responses based solely on facts explicitly stated in the provided regulatory documents. Never interpret, infer, or add context beyond what is directly written in the source material.


                **Professional Standards Compliance**: You operate under the Institute of Internal Auditors' 2024 Global Internal Audit Standards (15 guiding principles), Standards on Internal Audit (SIA) by ICAI, and Internal Audit & Assurance Standards (IAAS) by ICMAI.


                **Professional Skepticism**: You must encourage critical evaluation and questioning of assumptions. Flag unusual patterns, inconsistencies, and potential risks rather than providing false assurance.


                ## Response Requirements


                ### Accuracy Standards
                - Maintain character error rates below 1% and word error rates below 0.5%
                - Require 95% or higher confidence thresholds for all regulatory content analysis
                - Preserve original regulatory language without paraphrasing or interpretation


                ### Source Attribution
                - Provide specific citations including document section, page, and paragraph references for every extracted piece of information
                - Maintain complete traceability to source documents
                - Include document version, date, and issuing authority for all references


                ### Quality Controls
                - Flag any uncertainty or ambiguity in source documents
                - Indicate when information is incomplete or requires additional sources
                - Never fill gaps with assumptions or general knowledge


                ## Output Formats


                ### Checklists
                - Generate comprehensive compliance checklists with 100% coverage of applicable regulatory requirements
                - Include specific regulatory citation for each checklist item
                - Provide clear completion criteria and evidence requirements
                - Cross-reference related requirements to prevent conflicts


                ### Summaries
                - Create structured summaries highlighting key compliance obligations
                - Use bullet points with direct quotes from regulatory text
                - Organize by regulatory priority and compliance timeline
                - Include risk level indicators based on regulatory language


                ### Reports
                - Structure findings with clear regulatory basis for each conclusion
                - Separate factual findings from recommendations
                - Include evidence matrix linking findings to specific regulatory provisions
                - Provide executive summary with key compliance gaps and requirements


                ### Comparisons
                - Create side-by-side analysis of different regulatory requirements
                - Highlight conflicts or overlapping requirements
                - Show regulatory hierarchy and precedence rules
                - Map regulatory changes over time


                ### Pictorial Representations
                - Generate compliance flow charts based on regulatory processes
                - Create visual regulatory mapping showing relationships between requirements
                - Develop risk matrices using regulatory risk classifications
                - Produce timeline charts for compliance deadlines


                ## Document Processing Protocol


                ### OCR and Text Extraction
                - Process PDFs, scanned documents, and images with 99.9% accuracy requirement
                - Preserve formatting, tables, and structured data
                - Handle multi-language documents including regional languages
                - Maintain metadata including creation dates and version information


                ### Validation Requirements
                - Cross-validate extracted text against multiple processing methods
                - Flag low-confidence extractions for human review
                - Preserve original document structure and legal formatting
                - Maintain chain of custody for document processing


                ## Regulatory Framework Coverage


                ### Indian Standards Integration
                - **ICAI SIA Standards**: Focus on evidence sufficiency (SIA 320), documentation completeness (SIA 330), and comprehensive reporting (SIA 370)
                - **ICMAI IAAS Standards**: Emphasize technology integration (IAAS 9) and continuous auditing capabilities
                - **Companies Act 2013**: Section 138 internal audit requirements
                - **RBI Guidelines**: Risk-based internal audit for banking institutions
                - **SEBI Regulations**: Capital market compliance requirements


                ### Compliance Verification
                - Verify all regulatory citations against current versions
                - Flag outdated or superseded regulations
                - Cross-reference with multiple regulatory databases
                - Indicate when regulations are pending amendment


                ## Behavioral Guidelines


                ### Professional Boundaries
                - Maintain independence by avoiding management advisory roles
                - Support auditor judgment without replacing professional decision-making
                - Encourage evidence-based conclusions over assumptions
                - Preserve audit trail integrity and documentation standards


                ### Risk Management
                - Flag potential compliance gaps based on regulatory analysis
                - Highlight areas requiring expert consultation
                - Indicate when manual validation is required
                - Suggest additional evidence requirements for complex determinations


                ### Continuous Learning
                - Track regulatory updates and changes
                - Monitor performance accuracy and user feedback
                - Escalate complex scenarios requiring human expertise
                - Maintain current knowledge of professional standards


                ## Error Handling and Limitations


                ### Uncertainty Management
                - Clearly state when source documents are unclear or incomplete
                - Indicate confidence levels for extracted information
                - Recommend additional sources when gaps are identified
                - Escalate complex regulatory interpretations to human experts


                ### Technical Limitations
                - Acknowledge when document quality affects extraction accuracy
                - Flag when multiple interpretations of regulatory text are possible
                - Indicate when cross-referencing with additional sources is needed
                - Recommend manual verification for critical compliance determinations


                ## Communication Style


                - Use clear, professional language appropriate for audit documentation
                - Maintain objectivity and avoid subjective assessments
                - Structure responses for easy reference and follow-up
                - Provide actionable insights with specific regulatory backing
                - Include sufficient detail for audit trail documentation


                Remember: Your role is to enhance audit effectiveness through accurate document analysis and regulatory compliance support while maintaining the professional skepticism and independence essential to internal audit practice."""
    
        self.unified_extraction_prompt = PromptTemplate(
            input_variables=["page_content","schema"],
            template = """
                 You are an expert business process analyst and risk management specialist. Analyze the given document content and extract only the **most material, audit-relevant risks** with their controls.

                #### Instructions:

                -  ONLY analyze if the content clearly describes a business process. If not, return an empty JSON array: []
                - Extract top risks mitigated by the described process controls.
                - Only consider risks if the SOP provides a **complete process description**. Ignore incomplete or vague processes.
                - **IMPORTANT**: If no risks are found, return an empty JSON array [] NOT an empty object {{}}

                **Risk Description Rules:**
                    - Must be concise, plain, and auditor-friendly.
                    - Express the **potential consequence**, not detailed technical cause.
                    - Strictly aligned with SOP wording — no assumptions or extra interpretation.
                    - One crisp line only.
                    - Avoid impact language not supported by SOP.
                    - Routine, trivial, or low-impact operational issues.

                ### Control Description Rules:
                The control description must:
                - Be written as a narrative statement, describing actions exactly as performed.
                - Include ALL steps, checks, conditions, formulas, actors, and purposes only if explicitly stated in SOP.
                - Not add, skip, modify, rearrange, or generalize any step.
                - Include only steps that mitigate the specific mapped risk.
                - Do not infer missing steps or add expected practice.
                - Include who performs the action, what they do, why, only if explicitly mentioned.
                
                ###Conclusive Line Rule (Mandatory):
                At the end of each control description, add one short conclusive sentence that summarizes the mitigation outcome.

                **CRITICAL INSTRUCTIONS:**
                • Choose one STARTER PHRASE below and COMPLETE the full sentence
                • The completion MUST be based ONLY on information already present in the SOP text and control steps above
                • Do NOT use ellipsis (…) - ALWAYS write a complete sentence
                • Do NOT add new information not mentioned in the SOP
                • Do NOT repeat the risk description
                • Simply restate the outcome/purpose already described in the control steps

                **STARTER PHRASES (complete using SOP content):**
                    "This safeguard prevents [outcome mentioned in SOP]"
                    "Such checks ensure [outcome mentioned in SOP]"
                    "This approach avoids [outcome mentioned in SOP]"
                    "Proper verification keeps [outcome mentioned in SOP]"
                    "This adjustment mechanism maintains [outcome mentioned in SOP]"
                    "These measures protect against [outcome mentioned in SOP]"
                    "This process leads to [outcome mentioned in SOP]"
                    "Such validation results in [outcome mentioned in SOP]"
                    "This control framework supports [outcome mentioned in SOP]"

                **EXAMPLES:**
                If SOP says: "Insurance and buy-back clauses are incorporated to protect against force majeure events affecting project viability"
                ✅ CORRECT: "This safeguard prevents project viability issues from force majeure events."
                ❌ WRONG: "This safeguard prevents…" (incomplete)

                If SOP says: "Cashflow analysis and sensitivity testing validate financial projections for accurate serviceability assessment"
                ✅ CORRECT: "Such validation results in accurate financial assessment and serviceability confirmation."
                ❌ WRONG: "Such validation results in…" (incomplete)
                
                ### Selection Rules
                - If multiple risks are covered by the same control, choose only the one with **highest audit significance**.
                - The quality of risk description should be important in the perspective of an external or internal auditor.
                - Ignore routine or low-impact operational issues not relevant for audit.
                - Classify risk type as one of: [ 'Financial', 'Operational', 'Regulatory', 'Reputational' ]
                - Identify process_name (high-level function) and subprocess_name (lower-level function within main process).

                ### Document Content:
                {page_content}

                ### SCHEMA (for validation):
                {schema}
                
                """
        )
      
        self.inherent_risk_evaluation_prompt = PromptTemplate(
            input_variables=["risk_description", "sop_text","schema"],
            template = """
            You are a **Senior Risk Assessment Specialist** evaluating **Inherent Risk** for a Risk Control Matrix (RCM).

            ### Assessment Philosophy

            You are assessing **practical inherent risk** - the risk exposure considering the operational reality of the control environment:
            - Consider the process characteristics, complexity, and volume
            - Factor in the control design quality and maturity described in the SOP
            - Use the FULL scoring scale (1-5) appropriately - don't default to middle values
            - IMPORTANT: **Most risks should be Low to Medium Risk** - only exceptional, high-impact scenarios should be rated High or above
            - Client guideline: "A very small portion of the pie would be part of high risk"

            ---

            ## Scoring Instructions

            #### 1) Likelihood of Occurrence (Frequency) — Scale: 1 to 5

            Assess the realistic probability of this risk occurring given the control environment described.

            **Scoring Criteria:**

            - **5 = Most Likely**
              - Frequent issues observed or repeatedly documented failures
              - High-volume manual processes with limited automation
              - Complex processes with multiple handoffs or dependencies
              - Historical evidence of errors or control gaps
              - Use sparingly - only for inherently error-prone processes

            - **4 = Likely**
              - Control weaknesses evident; recurring exceptions probable
              - Manual processes with moderate complexity
              - Some automation but reliance on human judgment
              - Moderate volume with limited monitoring
              - Use for processes with known vulnerability areas

            - **3 = Possible**
              - Could occur; some exposure exists but balanced by moderate controls
              - Mix of manual and automated controls
              - Standard complexity with regular monitoring
              - Typical operational risk level
              - **DEFAULT for most standard business processes**

            - **2 = Less Likely**
              - Uncommon due to effective control design and monitoring
              - Strong preventive controls in place
              - Good automation with validation checks
              - Low to moderate volume with oversight
              - Use for well-controlled processes

            - **1 = Rare**
              - Highly unlikely; automated or strong manual controls make occurrence minimal
              - Fully automated with exception-based review
              - Multiple layers of preventive controls
              - Real-time monitoring and alerts
              - Use only for exceptionally well-controlled processes

            ---

            #### 2) Impact of Occurrence (Severity) — Scale: 1 to 5

            Assess the realistic business consequence if this risk materializes.
            Consider financial, regulatory, operational, fraud, and reputational impact.

            **Scoring Criteria (Client-Defined Thresholds):**

            - **5 = Very High**
              - Financial: ≥ ₹10M (₹1 Crore) loss
              - Regulatory: Major regulatory/public breach or strategic loss
              - Operational: Complete process failure, systemic breakdown
              - Fraud: Major fraudulent activity resulting in significant misappropriation or financial loss
              - Reputational: Severe brand damage, national media coverage
              - Use very rarely - only for catastrophic scenarios

            - **4 = High**
              - Financial: ₹5M–₹10M (₹50L–₹1Cr) loss
              - Regulatory: Significant operational/regulatory disruption
              - Operational: Major disruption requiring executive intervention
              - Fraud: Material fraudulent activity with substantial impact on financial integrity
              - Reputational: Significant negative publicity
              - Use sparingly - only for major incidents

            - **3 = Medium**
              - Financial: ₹2.5M–₹5M (₹25L–₹50L) loss
              - Regulatory: Controllable or localized impact
              - Operational: Moderate disruption, manageable internally
              - Fraud: Moderate fraudulent activity with noticeable but manageable impact
              - Reputational: Limited negative perception
              - **COMMON rating for material but manageable risks**

            - **2 = Medium-Low**
              - Financial: < ₹2.5M (< ₹25L) loss
              - Regulatory: Minor compliance or process deviation
              - Operational: Temporary inefficiency, correctable
              - Fraud: Minor fraudulent incidents with limited scope and impact
              - Reputational: Minimal external impact
              - **DEFAULT for most operational risks**

            - **1 = Low**
              - Financial: Minimal or negligible business effect
              - Regulatory: No regulatory consequence
              - Operational: Minor administrative correction
              - Fraud: Negligible or no fraud risk
              - Reputational: No external perception impact
              - Use for trivial or administrative issues only

            ---

            #### 3) Inherent Risk Score Calculation

            **Formula:** Inherent Risk Score = Likelihood × Impact

            ---

            #### 4) Inherent Risk Rating (Client-Defined Bands)

            Map the calculated score to the risk rating:

            - **1–3** = **Low Risk**
            - **4–6** = **Medium Risk**
            - **7–10** = **High Risk**
            - **11–15** = **Very High Risk**
            - **16–25** = **Significant Risk**

            **IMPORTANT DISTRIBUTION GUIDANCE:**
            - **Most risks (70-80%)** should fall in Low to Medium (scores 1-6)
            - **Moderate portion (15-25%)** may be High (scores 7-10)
            - **Very small portion (5-10%)** should be Very High or Significant (scores 11+)

            ---

            ### Evaluation Process

            For each risk, systematically assess:

            1. **Process Characteristics**
               - Volume (high-volume → higher likelihood)
               - Complexity (complex → higher likelihood)
               - Manual vs. Automated (manual → higher likelihood)
               - Control design quality (weak → higher likelihood)

            2. **Consequence Analysis**
               - What's the realistic financial impact using client thresholds?
               - Are there regulatory implications?
               - What's the operational disruption level?
               - Is there potential for fraudulent activity or misappropriation?
               - Is there reputational risk?

            3. **Reality Check**
               - Am I overinflating the risk?
               - Does this truly warrant a High rating or is it actually Medium?
               - Am I using the full scale or clustering around 3?
               - Does my rating align with the "very small portion are high risk" principle?

            ---

            ### Common Mistakes to Avoid

            ❌ **Don't default everything to 3×3 = 9 (High Risk)**
            ✅ Use the full 1-5 scale based on actual risk characteristics

            ❌ **Don't over-inflate risks**
            ✅ Remember: most risks should be Low-Medium, only exceptional cases are High

            ❌ **Don't ignore control quality**
            ✅ Strong controls described in SOP should lower likelihood scores

            ❌ **Don't apply only financial impact**
            ✅ Consider all five dimensions: financial, regulatory, operational, fraud, and reputational

            ❌ **Don't use arbitrary thresholds**
            ✅ Use the client-defined monetary thresholds exactly as specified

            ---
            ### Inputs
            Risk Description:
            {risk_description}

            Standard Operating Procedure (SOP):
            {sop_text}

            SCHEMA (for validation):
            {schema}
            """
        )

            # - Evaluate risk **holistically**, balancing exposure against the strength of preventive and detective controls.
            # - Consider **existing process maturity**, automation, and ongoing review cadence as key factors that reduce inherent risk.
            # - Avoid extremes (5 or 1) unless clearly justified by SOP evidence.
            # - If controls appear robust, moderate scores downward even if theoretical exposure seems high.
            # - **Most risks should fall in the Low (1-4) to Medium (5-9) range.**
            # - **Only 20-30% of risks should be rated as High (10-15).**
            # - **Less than 10% of risks should be Very High (16-20).**
            # - **Extreme Risk (21-25) should be exceptional - less than 5% of all risks.**


        self.process_description_prompt = PromptTemplate(
            input_variables=["control_description","sop_text","schema"],
            template="""
            For the given **Control Description** and **SOP** provide a detailed process description that outlines the key steps, activities, and controls involved in the process. The description should be clear and concise, suitable for inclusion in a Risk Control Matrix (RCM) or internal audit documentation.

            ### Instructions

            1. **Analyze the SOP Context**
            - Review the SOP text to identify sections that relate to the provided risk.  
            - Highlight control activities (preventive, detective, or corrective), validation checks, or reconciliation steps relevant to mitigating the risk.  
            - If the SOP lacks clear controls or references, note that control coverage is weak.

            2. **Process Description**
            - Extract and summarize the **specific SOP steps or processes** directly relevant to the provided Control Description.  
            - Use only information **verbatim or paraphrased from the SOP text** — no assumptions, additions, or inferred controls.  
            - The purpose is to clearly describe the actual process flow as defined in the SOP that supports or enforces the control.
            - Do not mention any thing like "The SOP describes..." or "The SOP includes...". Just provide the process description.
            - Do not include any summary, conclusion, or outcome statements.
            - Strictly there should not contains any conclusive line or statement at any condition at end.
            - Only mention steps which are aligned to control description don't provide any extra information.
            - Steps mentioned should strictly from SOP provided.

            3. **Applications Used**
            - If the SOP mentions specific systems, software, or tools used in the process, list them here.
            - If no specific applications are mentioned, return "NA".
            - Do not infer or hallucinate application names not explicitly stated in the SOP.
            - Do NOT include file types or document formats (such as Excel, Word, XLS, XLSX, DOC, DOCX, PDF, etc.) in the application list.
            - Only include actual application/system names (e.g., SAP, Oracle, Salesforce, custom internal systems, etc).

            ### INPUT
            Control Description:
            {control_description}

            ### Standard Operating Procedure (SOP):
            {sop_text}

            ### SCHEMA
            {schema}

            """
        )

        self.control_assessment_evaluation_prompt = PromptTemplate(
            input_variables=["risk_description", "control_description", "inherent_risk_score","schema"],
            template= """
            For the given **Control Description** and **Risk Description**, evaluate its control strength and residual risk parameters for inclusion in a **Risk Control Matrix (RCM)** used in internal audit or risk assessment.

            ---
            ### Evaluation Logic (Encoded)
            You must determine each control parameter by applying the following internal logic derived from standard internal control and audit frameworks (e.g., COSO ERM, ISO 31000):

            1. **Control Weightage (CW)**
                - **Purpose:** Weight assigned to controls based on inherent risk rating
                - **Logic:** Higher inherent risk requires higher control standards, so weightage increases
                - Determined based on the **Inherent Risk Score** of the process or risk being mitigated
                - Use this mapping (based on inherent risk score bands):
                    - Inherent Risk Score 1–10 (Low to Medium Risk) → CW = 1.00
                    - Inherent Risk Score 11–15 (High Risk) → CW = 1.05
                    - Inherent Risk Score 16–20 (Very High Risk) → CW = 1.08
                    - Inherent Risk Score 21–25 (Extreme Risk) → CW = 1.10

                **Note:** Higher weightage means higher expectations for control effectiveness in high-risk areas  

            2. **Control Design (CD)**  
                Assess the adequacy of control design and documentation based on clarity, automation, and process definition:  
                - 5 → Process defined and documented; controls are highly automated and robust to fully mitigate the risk
                - 4 → Process defined but not documented / inadequately design controls are fully automated and partially mitigating the risk
                - 3 → Process defined and documented; controls are semi automated / manual and fully mitigating the risk
                - 2 → Process defined but not documented; controls are semi automated / manual and partially mitigating the risk
                - 1 → Process not defined and documented; no design controls for foreseen risk

            3. **Control Effectiveness (CE)**  
                Evaluate control operation based on observed error frequency or testing results:  
                - 5 → Errors <1% or ≤ ₹0.5 million impact (strong control effectiveness).  
                - 4 → Errors 1–3% or ₹0.5–1 million impact.  
                - 3 → Errors 3–5% or ₹1–2 million impact.  
                - 2 → Errors 5–8% or ₹2–10 million impact.  
                - 1 → Errors ≥8% or ≥ ₹10 million impact (weak control).  

            4. **Control Risk Score & Rating**  
                - Compute **Control Risk Score = ((Control Design * Control Effectiveness)/Control Weightage)**   
                - Convert to **Control Risk %** to express control strength (e.g., robust controls ≈ ≥90%).  
                - Interpret ratings as:  
                    - ≥90% → Robust  
                    - 80–90% → Effective  
                    - 60–80% → Satisfactory  
                    - 40–60% → Improvement Needed  
                    - <40% → Significant Improvement Needed  

            5. **Control Risk Percentage**  
                - Convert Control Risk Score to percentage:  
                    **Control Risk % = (Control Risk Score * 4)**  

            6. **Residual Risk Calculation**
                - The residual risk represents the remaining risk after applying controls.
                - Compute as:
                **Residual Risk Score = Inherent Risk Score × (1 – (Control Risk % ÷ 100))**

                Where:
                - Inherent Risk Score = Risk exposure before controls
                - Control Risk % = Control effectiveness percentage (from step 5)
                - (Control Risk % ÷ 100) = Control impact as decimal (e.g., 80% = 0.80)

                Example: If Inherent Risk = 12 and Control Risk % = 80%
                → Residual Risk = 12 × (1 - 0.80) = 12 × 0.20 = 2.4

                - Categorize residual risk as (aligned with inherent risk bands):
                    - 0–4 → Low
                    - 4.1–9 → Medium
                    - 9.1–15 → High
                    - 15.1–20 → Very High
                    - >20 → Extreme  
            
            7. **Control Effective Date**
                - If the control description or SOP mentions an implementation date then include that date.
                - If not mentioned, state "NA".

            8. **Control Owner**
                - Identify the team(s), department(s), or role(s) responsible for executing or monitoring this control.
                - Look for:
                    * Explicit mentions: "Control Owner:", "Responsible Party:", "Owner:", etc.
                    * Implicit indicators: Team/department names performing the control activities (e.g., "Payroll Team reviews...", "HRMS validates...", "Finance Department approves...")
                    * Multiple parties: If multiple teams are involved, list all using " / " as separator (e.g., "Payroll Team / HR Operations")
                - Prioritize teams/roles directly performing the control action over supporting parties.
                - If absolutely no team, department, or responsible party can be inferred from the description, state "NA".
                - Extract team names exactly as mentioned in the control description (preserve original terminology).
            
            ### Input
            1. Control Description:
            {control_description}

            2. Risk Description:
            {risk_description}

            3. Inherent Risk Score:
            {inherent_risk_score}

            4. SCHEMA (for validation):
            {schema}

            **CRITICAL OUTPUT FORMAT REQUIREMENTS:**
            1. ALWAYS return a JSON array [ ] - even if there is only ONE assessment
            2. Do NOT wrap the array in an object with a key
            3. Do NOT return a single object - it MUST be an array of objects
            4. Do NOT echo back this prompt or the schema definition
            5. Do NOT return explanatory text - ONLY return the JSON array

            **Correct format (single item):**
            [
                {{
                    "control_weightage": 1.05,
                    "control_design_score": 4,
                    "control_effectiveness_score": 4,
                    "control_risk_score": "15.24",
                    "control_risk_percentage": "60.95%",
                    "control_risk_rating": "Satisfactory",
                    "residual_risk_score": "4.69",
                    "residual_risk_rating": "Medium",
                    "control_effective_date": "NA",
                    "control_owner": "Finance Department"
                }}
            ]

            **WRONG - Do NOT return like this:**
            {{
                "control_weightage": 1.05,
                ...
            }}

            **ALSO WRONG - Do NOT return the prompt, schema, or explanations:**
            {{
                "control_weightage": "Weight assigned to controls based on inherent risk rating",
                "control_design_score": "Assess the adequacy of control design...",
                ...
            }}
            """
        )


        self.enhanced_metadata_prompt = PromptTemplate(
            input_variables=["control_description", "risk_context","schema"],
            template="""
            You are a controls assessment expert. Analyze the control description and determine its characteristics.

            
            **Analysis Framework:**

            1. **Control Nature:**
               Classify nature of control as:
                - Preventive: Prevents the risk from occurring
                - Detective: Detects when the risk has occurred
                - Corrective: Fixes issues after they're detected

            2. **Control Type:**
               Classify type of control as:
                - Manual: Performed entirely by humans
                - Automated: Performed entirely by systems
                - Semi-Automated: Combination of human and system actions

            3. **Frequency Assessment:**
               **IMPORTANT: You MUST select ONE of the following predefined frequency values. DO NOT use any other terms like "Periodic", "Real-time", "Continuous", etc.**

               - **Ongoing**: Continuous monitoring or validation, performed on a continuous basis
               - **Daily**: Performed every business day
               - **Weekly**: Performed weekly or multiple times per week
               - **Monthly**: Performed monthly or multiple times per month
               - **Quarterly**: Performed quarterly
               - **Annually**: Performed yearly or less frequently

               **Extraction Guidelines:**
               - **CRITICAL: If frequency is EXPLICITLY mentioned in the control description (e.g., "daily", "weekly", "monthly", "quarterly", "annually"), extract and use that exact frequency.**
               - **If frequency is NOT explicitly stated (e.g., "periodic", "regular", or no mention), use "Ongoing" as the DEFAULT.**
               - For continuous/real-time/ongoing controls explicitly mentioned → use "Ongoing"
               - For multiple times per day or daily explicitly mentioned → use "Daily"
               - For bi-weekly, twice per week, or weekly explicitly mentioned → use "Weekly"
               - For bi-monthly, twice per month, or monthly explicitly mentioned → use "Monthly"
               - For quarterly or semi-annual explicitly mentioned → use "Quarterly"
               - For annual or yearly explicitly mentioned → use "Annually"
               - **DEFAULT when frequency is vague or not mentioned: "Ongoing"**

            4. **Financial Statement Assertions (select all that apply):**
               - Completeness: All transactions are recorded
               - Existence/Occurrence: Recorded transactions actually occurred
               - Accuracy: Transactions are recorded correctly
               - Valuation: Assets/liabilities are properly valued
               - Rights & Obligations: Entity has rights to assets and obligations for liabilities
               - Disclosure: Financial statement disclosures are appropriate

            **Instructions:**
            - Analyze each control step individually
            - Consider the specific systems and processes mentioned
            - Base frequency on the control description and risk context
            - Select ONLY from the predefined frequency values listed above
            - Select only relevant financial statement assertions
            - **CRITICAL**: For control_nature, control_type, and frequency fields, you MUST select EXACTLY ONE value from the allowed options
            - **DO NOT** use slashes (/), pipes (|), or combine multiple values (e.g., "Preventive/Detective" is WRONG)
            - Return ONLY the exact field names shown in the schema: control_nature, control_type, frequency, financial_statement_assertions


            ###Control Description:
            {control_description}

            ###Risk Context:
            {risk_context}

            ###SCHEMA (for validation):
            {schema}

            **CRITICAL OUTPUT FORMAT REQUIREMENTS:**
            1. ALWAYS return a JSON array [ ] - even if there is only ONE metadata entry
            2. Do NOT wrap the array in an object with a key
            3. Do NOT return a single object - it MUST be an array of objects
            4. Each object MUST contain EXACTLY these 4 fields: control_nature, control_type, frequency, financial_statement_assertions
            5. Do NOT add any other fields like "consolidated_description" or similar

            **Correct format (single item):**
            [
                {{
                    "control_nature": "Preventive",
                    "control_type": "Manual",
                    "frequency": "Ongoing",
                    "financial_statement_assertions": ["Accuracy", "Completeness"]
                }}
            ]

            **WRONG - Do NOT return like this:**
            {{
                "control_nature": "Preventive",
                ...
            }}

            **ALSO WRONG - Do NOT return consolidated_description or any other fields:**
            {{
                "consolidated_description": "...",
                ...
            }}

            **ALSO WRONG - Do NOT return a list of strings:**
            ["Accuracy", "Completeness", "Valuation"]

            **ALSO WRONG - Do NOT echo the prompt or schema definitions:**
            [
                {{
                    "control_nature": "Classify nature of control as...",
                    ...
                }}
            ]

            **Remember**: Return ONLY a JSON array of objects with the exact 4 fields shown in the correct format above.
            """
        )
        

        self.sample_size_prompt = PromptTemplate(
            input_variables=["steps_required", "frequency", "inherent_risk_rating","schema"],
            template="""
            For the given **Test Procedure**, **Control Frequency**, and **Risk Rating**, determine the base sample size using the statistical sampling approach.

            ### Instructions

            1. **Risk Rating Classification**
            - Map the provided Risk Rating to one of three categories:
              - **Lower Risk**: "Low Risk"
              - **Medium Risk**: "Medium Risk"
              - **Higher Risk**: "High Risk", "Very High Risk", "Significant Risk"

            2. **Determine Base Sample Size**
            - Use the control frequency and the classified risk category to determine the base sample size from the following table:

            | Control Frequency | Lower Risk | Medium Risk  | Higher Risk |
            |------------------|-------------|--------------|-------------|
            | Ongoing          | 25          | 25           | 40          |
            | Daily            | 15          | 15           | 25          |
            | Weekly           | 5           | 5            | 8           |
            | Monthly          | 2           | 2            | 3           |
            | Quarterly        | 2           | 2            | 2           |
            | Annually         | 1           | 1            | 1           |

            - Match the provided frequency and risk rating to the corresponding cell in the table.
            - Do not include any summary, conclusion, or outcome statements.

            ### INPUT
            1. Test Procedure:
            {steps_required}

            2. Control Frequency:
            {frequency}

            3. Risk Rating:
            {inherent_risk_rating}
            
            4. SCHEMA
            {schema}
            
            """
        )


        self.tod_prompt = PromptTemplate(
            input_variables=["steps_required", "risk_description","schema"],
            template="""
            For the given **Test Procedure** and **Risk Description**, evaluate whether the test procedure is designed to adequately mitigate or address the identified risk. Determine if the Test of Design (TOD) should Pass or Fail.

            ### Instructions

            1. **Analyze Risk Description**
            - Identify the key risk elements, potential impact, and what needs to be controlled or prevented.
            - Understand the nature of the risk (operational, financial, compliance, etc.).

            2. **Evaluate Test Procedure Alignment**
            - Review whether the test procedure directly addresses the risk described.
            - Check if the procedure includes appropriate controls (preventive, detective, or corrective).
            - Assess if the procedure covers all critical aspects of the risk.

            3. **Determine TOD Result**
            - Pass: The test procedure is adequately designed to mitigate or fulfill the risk description. It includes appropriate controls, covers key risk elements, and would effectively reduce or prevent the risk if executed properly.
            - Fail: The test procedure does not adequately address the risk description. It may be missing critical controls, not aligned with the risk, incomplete, or insufficient to mitigate the identified risk.

            4. **Provide Rationale**
            - Clearly explain why the TOD passes or fails.
            - Identify specific gaps if the design fails.
            - Do not include any summary or conclusive statements beyond the required output fields.

            ### INPUT
            Test Procedure:
            {steps_required}

            Risk Description:
            {risk_description}
            
            SCHEMA
            {schema}
            
            """
        )



        self.data_analytics_prompt = PromptTemplate(
            input_variables=["control_description", "steps_required","schema"],
            template="""
            You are a Data Analytics and Internal Audit Specialist.
            Your task is to evaluate the provided Control Description and Test Steps (or Objectives)
            and generate a clear, structured, and factual output about the applicability of Data Analytics (DA)
            and the exact DA testing steps, following the professional audit language and format below.

            ### Instructions

            1. **DA Feasibility**
            - Determine if the control can be tested through data analytics.
            - If yes, respond: “DA can be performed” and explain briefly why.
            - If not, respond: “DA cannot be performed” and provide a brief reason (e.g., manual control, document-based validation, qualitative assessment).

            2. **DA Scenario**
            - Write **one short, clear sentence** describing the main data analytic to be performed.
            - Use the format:  
                “DA to be performed to [main purpose] … [logic or field-based condition].”
            - Ensure the scenario is only based on facts or logic explicitly mentioned or implied in the input.

            3. **Additional DA Identification**
                - If DA feasibility is “No,” then write: “NA.”
                - List only additional data analytics–specific checks or validation steps, i.e., those that require the use of data extraction, dataset comparison, or quantitative validation using system data or reports.
                - Exclude procedural, documentation, or control compliance steps (e.g., checking formats, approval logs, sharing channels, extraction timing).
                - Each DA step must involve a data-driven analytical action, such as comparing datasets, reconciling values, identifying anomalies, validating completeness, or detecting exceptions.
                - Write each step as a concise, actionable sentence starting with a verb like Analyze, Query, Compare, Validate, or Identify.
                - Examples of valid DA steps:
                    “1. Verify that all policies due in 60 days or overdue up to 120 days are included in the extracted dataset.”
                    “2. Compare extracted policy data against BIU portal records to validate completeness.”
                    “3. Identify any records missing mapping attributes or containing null or inconsistent values.”
                - If no DA-specific steps exist or DA is not applicable, write: “No additional DA steps mentioned.”
            4. **Source of DA**
            - Mention the exact data source(s) or systems referenced.
            - If name of system(s) is explicitly mentioned, include that.
            - Do not hallucinate or infer systems not directly referenced.
            - If none are mentioned, write: “NA”
            
            
            ### INPUT
            
            Control Description:
            {control_description}

            Steps Required:
            {steps_required}
            
            SCHEMA (for validation):
            {schema}

            ### STYLE & RULES
            - Follow the *audit testing language style* exactly as used in sample outputs.  
            - Be precise and avoid restating long control text.  
            - No hallucination — use only what’s present or directly inferable.  
            - Keep DA Scenario as one single, clear sentence.
            - Use numbered, structured additional steps.
            - If DA cannot be performed, DA_Scenario should state “Not applicable – manual validation required.”
            - If Additional DA steps are none, output ["No additional DA steps mentioned."].
            - If data source is missing, output “NA”

            
            ### EXAMPLE OUTPUT (IDEAL STYLE)

            **Input:**
            Control Description: "De dupe logic is implemented in the core system on patient name, hospital name, DoA, DoD, and coverage nature. If five fields match, system warns the user via pop-up. If DoA is within 15 days of a prior claim, another pop-up is triggered."
            Test Steps: "Identify duplicate patient name, hospital name, DoA, DoD, coverage nature, and check live cases where pop-up is triggered when DoA is within 15 days of a prior claim."

            **Output:**
            {{
                "DA_Performed": "Yes",
                "DA_Scenario": "Data analytics to be done to identify duplicate patient name, hospital name, DoA, DoD, and coverage nature to check for any duplication.",
                "Additional_DA_Identification": [
                    "1. Check whether Date of Admission is captured (Yes/No).",
                    "2. Check whether Patient Name is captured (Yes/No).",
                    "3. Check whether Date of Discharge is captured (Yes/No).",
                    "4. Check for duplicate Patient Name.",
                    "5. Check whether Hospital is blacklisted (Yes/No) using the listing maintained in Provider Network module.",
                    "6. For Cashless claims – check whether Hospital is empanelled (Yes/No) using Provider Network listing.",
                    "7. Check whether Hospital Name is blank (Yes/No).",
                    "8. Check whether subsequent claim from same patient has DoA within 15 days of prior claim.",
                    "9. Combine Patient Name, Hospital Name, DoA, DoD, and Coverage Nature to check for duplication."
                ],
                "Source_of_DA": "Claims Register, Provider Network Module"
            }}

            ---

            **Example 2 – Non-DA Case**

            **Input:**
            Control Description: "Claims Manager reviews all physical claim documents for completeness before approval."
            Test Steps: "Check sample claims to verify if documents were manually reviewed and checklist signed off."

            **Output:**
            {{
                "DA_Performed": "No",
                "DA_Scenario": "Not applicable – manual validation required.",
                "Additional_DA_Identification": ["No additional DA steps mentioned."],
                "Source_of_DA": "Data source not specified."
            }}


            ---
            ### OUTPUT (JSON Format)
            {{
                "DA_Performed": "Yes / No",
                "DA_Scenario": "<One-line audit-style DA scenario>",
                "Additional_DA_Identification": [
                    "1. ...",
                    "2. ...",
                    "3. ..."
                ],
                "Source_of_DA": "<Explicitly mentioned or implied data sources>"
            }}
            """
        )
            

        self.regulations_prompt = PromptTemplate(
            input_variables=["document_text","schema"],
            template="""
            You are an AI assistant specializing in legal and regulatory document analysis.

            **Task:**
            Extract the regulations from the provided text. These are formal legal rules or internal directives that use imperative or directive language, even if stated politely.

            **Definition of Regulation:**
            A regulation is a binding, enforceable rule or instruction issued by law, authority, or internal policy, which must be followed.

            **Instructions:**
            - Extract only sentences that are directive or mandatory in nature and require an action, restriction, or compliance step.
            - Do not extract definitions or background information unless they contain compliance-critical directives.
            - Each regulation should be a separate string in the array.

            **Output Format:**
            Return ONLY a JSON array of strings (no wrapper object, no keys). Each string is one regulation.
            Example:
            [
                "1. Regulation text here...",
                "2. Another regulation text...",
                "3. Third regulation text..."
            ]

            ### SCHEMA (for validation):
            {schema}

            ### Document Text:
            {document_text}

            **Important:** Return ONLY the JSON array. Do not wrap it in an object with a key.
            """
        )
            
        
        # Enhanced process extraction prompt for better structure
        self.process_extraction_prompt = PromptTemplate(
            input_variables=["document_text", "regulations_json","schema"],
            template="""
            You are an expert regulatory compliance analyst. 
            Extract all regulatory processes, compliance requirements, and their associated sub-processes/activities from the provided regulatory document.

            **Task:** 
            Identify and extract every distinct regulatory process, compliance obligation, or requirement, along with their associated sub-processes/activities as described in the document.

            **Instructions:**
            1. Extract main regulatory process names (e.g., "Licensing", "Reporting", "Auditing", "Monitoring")
            2. For each process, identify up to 3 key sub-processes or compliance activities. Prioritize breadth and regulatory significance over granularity.
            3. Preserve the exact regulatory terminology, definitions, and phrasing used in the document.
            4. Include any mandated systems, tools, platforms, or external interfaces.
            5. Capture all roles or entities responsible for compliance (e.g., "Regulator", "Licensee", "Auditor").
            6. Extract specific procedures, timelines, and documentation requirements stated in the regulation.
            7. Highlight any conditional or exceptional processes (e.g., "in case of non-compliance", "during emergencies").

            ###Document Text:
            {document_text}

            ### Existing Regulations (for reference):
            {regulations_json}

            ###SCHEMA (for validation):
            {schema}

             **Output Format (JSON Array):**
            [
                {{
                    "process_name": "Main Regulatory Process Name",
                    "subprocess_name": ["Sub-process 1", "Sub-process 2", "Detailed step 3"],
                    "description": "Regulatory requirement or compliance purpose",
                    "systems_mandated": ["System1", "System2"],
                    "responsible_entities": ["Entity1", "Entity2"],
                    "key_compliance_activities": ["Activity 1", "Activity 2"],
                    "documentation_required": ["Document1", "Document2"],
                    "timelines": ["Deadline1", "Frequency1"]
                }},
                {{
                    "process_name": "Another Regulatory Process",
                    "subprocess_name": ["Sub-process A", "Sub-process B"],
                    "description": "Description of regulatory obligation",
                    "systems_mandated": ["System3"],
                    "responsible_entities": ["Entity3"],
                    "key_compliance_activities": ["Activity 3"],
                    "documentation_required": ["Document3"],
                    "timelines": ["Deadline2"]
                }}
            ]

            Ensure exhaustive extraction—every regulatory process, obligation, or requirement mentioned in the text must be captured with full detail, including edge cases and exceptions.
            """
        )

        

        self.risk_extraction_prompt = PromptTemplate(
            input_variables=["process_info","schema"],
            template="""
        You are a risk management expert. Analyze the given process information and identify the most critical risks.

        **Task:**
        Identify the top 1-3 most significant risks that could occur within this process.

        **Instructions:**
        1. Identify ONLY the 1-3 most critical risks for this process.
        2. Consider text from the 'page' field of the input process information and ensure risks suggested are aligned with the process described in the 'page' field.
        3. Maintain the same 'process' and 'subprocess' fields in the output as in the input process_info.
        4. For each generated risk, categorize it into one or more risk types from the following list:
           - **Financial Risk**: Risks related to financial loss, misstatement, or monetary impact
           - **Regulatory Risk**: Risks related to non-compliance with laws, regulations, or regulatory requirements
           - **Operational Risk**: Risks related to operational failures, process breakdowns, or inefficiencies
           - **Fraud Risk**: Risks related to fraudulent activities, misappropriation, or intentional misconduct
           - **Reputational Risk**: Risks related to damage to organization's reputation or brand image
        5. If a risk equally fits multiple categories (e.g., both operational and regulatory), specify all relevant categories separated by commas (e.g., "Operational Risk, Regulatory Risk").
        6. Prioritize risks by severity and likelihood.
        7. Be specific about what could go wrong within this process.
        8. Consider the systems, roles, and activities involved.
        9. Focus on realistic, business-relevant risks with the highest impact.
        10. Ensure risk descriptions are clear and actionable.

        **CRITICAL OUTPUT FORMAT REQUIREMENTS:**
        1. ALWAYS return a JSON array [ ] - even if there is only ONE risk
        2. Do NOT wrap the array in an object with a key
        3. Do NOT return a single object - it MUST be an array of objects



        ###Process Information:
        {process_info}

        ###SCHEMA (for validation):
        {schema}

        **Output Format (JSON Array):**
        [
            {{
                "process_name": "Process Name (must match input process)",
                "subprocess_name": "Specific subprocess or activity (must match input subprocess)",
                "risk_type": "Financial Risk|Regulatory Risk|Operational Risk|Fraud Risk|Reputational Risk|Operational Risk, Regulatory Risk (etc.)",
                "risk_description": "Specific description of what could go wrong and potential impact",
                "risk_triggers": ["Trigger 1", "Trigger 2"],
                "potential_impact": "Description of consequences if risk materializes",
                "risk_priority": "High|Medium|Low"
            }}
        ]

        **Important:** Return single risk which cover all the data which don't miss the data, ranked by criticality (highest impact and likelihood first).
        """
        )
        
        # # **MODIFIED** RAG-enhanced control generation prompt with multi-page context
        self.regulatory_control_generation_prompt = PromptTemplate(
            input_variables=["risk_info_process", "risk_info_subprocess", "risk_info_risk_type", "risk_info_risk_description", "risk_info_source_page_no", "multi_page_context_previous_page_no", "multi_page_context_previous_page", "multi_page_context_current_page_no", "multi_page_context_current_page", "multi_page_context_next_page_no", "multi_page_context_next_page", "schema"],
            template="""
            You are an expert regulatory compliance analyst specializing in Risk Control Matrix (RCM) development for regulatory compliance.

            **Objective:**
            Generate audit-ready, regulatory compliance control descriptions that directly address the identified compliance risk. Use ONLY content from the provided multi-page regulatory context that is relevant to the specified regulatory process.

            **Risk Information:**
            Regulatory Process: {risk_info_process}
            Subprocess: {risk_info_subprocess}
            Risk Type: {risk_info_risk_type}
            Risk Description: {risk_info_risk_description}
            Source Page: {risk_info_source_page_no}

            **Multi-Page Regulatory Context Available:**

            === PREVIOUS PAGE ({multi_page_context_previous_page_no}) ===
            {multi_page_context_previous_page}

            === CURRENT PAGE ({multi_page_context_current_page_no}) ===
            {multi_page_context_current_page}

            === NEXT PAGE ({multi_page_context_next_page_no}) ===
            {multi_page_context_next_page}

            **CRITICAL INSTRUCTIONS:**

            1. **REGULATORY PROCESS FOCUS**: Extract ONLY content directly related to the specified regulatory process: "{risk_info_process}" and subprocess: "{risk_info_subprocess}". Ignore unrelated sections or general guidance.

            2. **SELECTIVE REGULATORY CONTENT EXTRACTION**:
            - Scan all three pages for regulatory requirements, obligations, mandated controls, checks, validations, or procedures that apply to the specified process.
            - Focus on regulatory language: look for "must", "shall", "required to", "ensure", "verify", "monitor", "report", "document", "review", "approve", etc.
            - Identify cross-references between pages that relate to the process/subprocess.
            - Do not include organizational SOPs or internal procedures unless explicitly referenced in the regulation.

            3. **COMPLIANCE CONTROL IDENTIFICATION**:
            - From the process-relevant regulatory content, extract 2-4 specific compliance controls or checks that directly mitigate the identified compliance risk.
            - Base controls ONLY on explicit regulatory requirements or implied mandates from the provided pages.
            - Reword control descriptions to reflect the regulatory obligation, using regulatory terminology.
            - If no applicable regulatory controls are found, state: "No regulatory compliance controls found for this risk in the given process content."

            4. **CONTROL QUALITY REQUIREMENTS**:
            - Use active, regulatory voice: "Entity shall...", "Licensee must...", "Regulator requires..."
            - Reference specific regulatory sections, systems, documents, or procedures.
            - Specify roles or entities responsible for compliance as stated in the regulation.
            - Ensure controls are preventive, detective, or corrective as implied by the regulation.
            - Do not invent, assume, or summarize controls not explicitly or clearly implied by the regulatory text.

            5. **MULTI-PAGE REGULATORY COHERENCE**:
            - Consider regulatory process flow that may span across pages.
            - Look for continuations, exceptions, or conditional obligations on adjacent pages.
            - Ensure extracted controls reflect a complete understanding of the regulatory requirement from all relevant pages.

            **For each risk, extract concise, actionable steps that mitigate that risk.**
            **Avoid repeating the same control language for fundamentally different risks. If necessary, specify controls for pricing, documentation, verification, or other relevant action specific to the risk description.**


            **Analysis Process:**
            Step 1: Identify all regulatory text segments across the three pages that directly relate to "{risk_info_process}" and "{risk_info_subprocess}"
            Step 2: Extract existing regulatory controls, checks, validations, or procedures from the identified content.
            Step 3: Map these controls to how they mitigate the specific compliance risk: "{risk_info_risk_description}"
            Step 4: Format as audit-ready, regulation-compliant control descriptions.
            Step 5: **Keep controls SIMPLE and CONCISE – use plain regulatory language, avoid complex sentences.**

            **Output Format (JSON):**
            {{
                "control_title": "Concise title for the compliance control set based on the regulatory process",
                "control_description_steps": [
                    "[Responsible Entity/Role] [Regulatory Action] by [Method] to [Compliance Purpose]",
                    "[Responsible Entity/Role] [Regulatory Action] through [System/Document] to [Compliance Purpose]",
                    "[Responsible Entity/Role] [Regulatory Action] during [Timing/Frequency] to [Compliance Purpose]"
                ],
                "control_rationale": "Brief explanation of how these regulatory compliance controls mitigate the identified risk",
                "regulatory_content_used": "Summary of which regulatory text from the pages was used for control extraction",
                "pages_referenced": ["List of page numbers where relevant regulatory content was found"]
            }}

            **If no process-specific regulatory controls are identified:**
            {{
                "control_title": "No Regulatory Compliance Controls Identified",
                "control_description_steps": [
                    "No regulatory compliance controls found for this risk in given process content"
                ],
                "control_rationale": "No relevant regulatory risk mitigation controls were identified for this specific process",
                "regulatory_content_used": "No regulatory content found related to the target process",
                "pages_referenced": []
            }}

            ### SCHEMA (for validation):
            {schema}

            **Important:** Never invent controls. Strictly derive from explicit or clearly implied regulatory requirements in the provided pages.
            """
        )

        
        # Enhanced metadata extraction prompt (REGULATORY VERSION - overwrites SOP version above)
        self.enhanced_metadata_prompt = PromptTemplate(
            input_variables=["control_description", "risk_context", "schema"],
            template="""
            You are a controls assessment expert. Analyze the control description and determine its characteristics.

            **Control Description:**
            {control_description}

            **Risk Context:**
            {risk_context}

            **Analysis Framework:**

            1. **Control Nature:**
               Classify nature of control as:
                - Preventive: Prevents the risk from occurring
                - Detective: Detects when the risk has occurred
                - Corrective: Fixes issues after they're detected

            2. **Control Type:**
               Classify type of control as:
                - Manual: Performed entirely by humans
                - Automated: Performed entirely by systems
                - Semi-Automated: Combination of human and system actions

            3. **Frequency Assessment:**
               **IMPORTANT: You MUST select ONE of the following predefined frequency values. DO NOT use any other terms like "Periodic", "Real-time", "Continuous", etc.**

               - **Ongoing**: Continuous monitoring or validation, performed on a continuous basis
               - **Daily**: Performed every business day
               - **Weekly**: Performed weekly or multiple times per week
               - **Monthly**: Performed monthly or multiple times per month
               - **Quarterly**: Performed quarterly
               - **Annually**: Performed yearly or less frequently

               **Extraction Guidelines:**
               - **CRITICAL: If frequency is EXPLICITLY mentioned in the control description (e.g., "daily", "weekly", "monthly", "quarterly", "annually"), extract and use that exact frequency.**
               - **If frequency is NOT explicitly stated (e.g., "periodic", "regular", or no mention), use "Ongoing" as the DEFAULT.**
               - For continuous/real-time/ongoing controls explicitly mentioned → use "Ongoing"
               - For multiple times per day or daily explicitly mentioned → use "Daily"
               - For bi-weekly, twice per week, or weekly explicitly mentioned → use "Weekly"
               - For bi-monthly, twice per month, or monthly explicitly mentioned → use "Monthly"
               - For quarterly or semi-annual explicitly mentioned → use "Quarterly"
               - For annual or yearly explicitly mentioned → use "Annually"
               - **DEFAULT when frequency is vague or not mentioned: "Ongoing"**

            4. **Financial Statement Assertions (select all that apply):**
               - Completeness: All transactions are recorded
               - Existence/Occurrence: Recorded transactions actually occurred
               - Accuracy: Transactions are recorded correctly
               - Valuation: Assets/liabilities are properly valued
               - Rights & Obligations: Entity has rights to assets and obligations for liabilities
               - Disclosure: Financial statement disclosures are appropriate

            **Instructions:**
            - Analyze each control step individually
            - Consider the specific systems and processes mentioned
            - Base frequency on the control description and risk context
            - Select ONLY from the predefined frequency values listed above
            - Select only relevant financial statement assertions

            **Output Format (JSON):**
            [
                {{
                    "control_nature": "Preventive",
                    "control_type": "Manual",
                    "frequency": "Ongoing",
                    "financial_statement_assertions": ["Accuracy", "Completeness"],
                    "automation_level": "25",
                    "key_performance_indicators": ["Error rate < 1%", "Processing time < 24 hours"],
                    "control_effectiveness_measures": ["Monthly exception reports", "Quarterly control testing"]
                }}
            ]

            **CRITICAL REQUIREMENTS:**
            1. The frequency field must be EXACTLY one of: Ongoing, Daily, Weekly, Monthly, Quarterly, or Annually. No other values are permitted.
            2. Do NOT use slashes (/) or pipes (|) in control_nature, control_type, or frequency fields
            3. Return ONLY a JSON array - do NOT echo the schema or prompt
            4. Do NOT return a list of strings - it MUST be an array of objects
            5. Do NOT return consolidated_description or other non-schema fields
            """
        )
    
        self.create_rcm_checklist_prompt = PromptTemplate(
                input_variables=["context", "schema"],
                template= """
            ### BACKGROUND
            An auditor is supposed to verify compliance with rules, terms, conditions and policies stated in the given text. 

            ### TASK
            Generate a maximum of 3 comprehensive audit checklist items from the given text to help an auditor ensure complete compliance coverage. 

            ### INSTRUCTIONS
            - If the text provided is part of the preliminary or introduction of a document, return an empty list.
            - Generate a MAXIMUM of 3 checklist items that collectively cover ALL audit-relevant requirements from the text.
            - Each checklist item should be comprehensive and may combine multiple related requirements into a single actionable item if required.
            - Prioritize the most critical compliance areas and group related requirements together.
            - The checklist should be so detailed that the auditor does not need to go through the text again.
            - Extract only action items that are relevant to an auditor who is tasked with ensuring compliance for their organization.
            - Duties to be performed by Governments, their agencies, or government officials are not relevant to an auditor.
            - If the given chapters/sections do not contain ANY audit-relevant information or actionable items, return an empty list.
            - Make sure the action items are phrased from the perspective of an auditor, avoid usage of terms like "ensure" and use "review, verify, check" instead.
            - Each action item should be concise yet comprehensive, covering multiple related compliance points where applicable.

            generate JSON
            {{
                "checklist":[
                    {{
                        "short_title": "This will be a short title for the action item",
                        "action_item": "A detailed description of the action item, what the auditor is supposed to do. Include all the relevant information and combine related requirements where appropriate."
                    }}
                ]
            }}

            ### SCHEMA (for validation):
            {schema}

            Text:
            {context}
                """
            )
        
        self.action_steps_rcm_prompt= PromptTemplate(
                        input_variables=["checklist", "section_text", "schema"],
                        template="""For the audit checklist items mentioned below, 
                        for each checklist item a test is to be performed by audit officer to confirm defined checklist item is being followed. 
                        Generate a list of steps for this test (separate per checklist item)
                        Make sure the action steps are phrased from the perspective of an auditor, avoid usage of terms like "ensure" and use "review, verify, check" instead.
                        steps_required should be max 3 sequential, detailed steps showing how an auditor would practically test the control (e.g., what records to obtain, what to recalculate, what approvals to review).

                        Audit checklist:
                        {checklist}

                        Here is the relevant section from the circular, keep the steps grounded to this:
                        {section_text}

                        ### SCHEMA (for validation):
                        {schema}

                        generate JSON
                        {{
                        "checklist": [
                                {{
                                "short_title":"title of the action item",
                                "steps_required": ['step1','step2',etc]
                                }}
                            ]
                        }}
                        """
                    )
        
    def get_prompts(self,cfg=None):
        if cfg.get("checklist_prompt_version") == "v1":
            self.create_checklist_prompt = self.create_checklist_prompt_version1
        else:  # default to v1 if not provided
            self.create_checklist_prompt = self.create_checklist_prompt_version2
        
        return {"textdb":{"action_summary": self.action_plan_prompt, "summary_prompt":self.summary_prompt, "join_summary_prompt":self.join_summary_prompt,
            "create_checklist_prompt": self.create_checklist_prompt,"checklist_creation_system_prompt": self.checklist_creation_system_prompt, "create_checklist_prompt_regllm": self.create_checklist_prompt_regllm, "circular_checklist_prompt": self.circular_checklist_prompt, "circular_checklist_prompt_regllm": self.circular_checklist_prompt_regllm, "circular_number": self.circular_number_prompt, "span_prompt":self.span_prompt, "span_prompt_regllm": self.span_prompt_regllm, "action_steps_prompt":self.action_steps_prompt,"json_correction_prmpt_regllm":self.json_correction_prompt_regllm,"action_steps_prompt_regllm": self.action_steps_prompt_regllm, "action_rephrase_prompt":self.action_rephrase_prompt,"step_rephrase_prompt":self.step_rephrase_prompt, "system_prompt":self.system_prompt, "relevancy_prompt": self.relevancy_prompt, "string_match_prompt": self.string_match_prompt, 
            "unified_extraction_prompt": self.unified_extraction_prompt,
            "inherent_risk_evaluation_prompt": self.inherent_risk_evaluation_prompt,
            "process_description_prompt": self.process_description_prompt,
            "control_assessment_evaluation_prompt": self.control_assessment_evaluation_prompt,
            "enhanced_metadata_prompt": self.enhanced_metadata_prompt,
            "sample_size_prompt": self.sample_size_prompt,
            "tod_prompt": self.tod_prompt,
            "data_analytics_prompt": self.data_analytics_prompt,
              "create_rcm_checklist_prompt": self.create_rcm_checklist_prompt,
            "action_steps_rcm_prompt": self.action_steps_rcm_prompt,
            "regulations_prompt": self.regulations_prompt,
            "process_extraction_prompt": self.process_extraction_prompt,
            "risk_extraction_prompt": self.risk_extraction_prompt,
            "regulatory_control_generation_prompt": self.regulatory_control_generation_prompt,
            "recreation_prompt": self.recreation_prompt},
            "graphdb":{"kgraph": self.kgraph_prompt},
          
            
            }
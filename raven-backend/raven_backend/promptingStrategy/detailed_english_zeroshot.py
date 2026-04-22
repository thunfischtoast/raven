import json

from raven_backend.models import load_model_from_schema
from raven_backend.utils.model_utils import generate_minimal_json


def create_prompt(input_text: str, template: str) -> str:
    template_schema = json.loads(template)

    return f"""\
    You are a radiology expert.
    Analyze the following radiology report and extract key information.
    Quote text passages that match the fields to be extracted verbatim.
    Avoid summarizing text.
    Avoid assigning the same text to multiple fields.

    Radiology Report: "{input_text}"

    *Additional instructions for specific fields*
    Imaging Technique: The complete imaging technique, including patient positioning and location, without date
    Comparison Study: All information about existing prior studies, especially the most recent study including date, if available.
    Clinical History: The complete mentioned medical history. For lengthy histories, include all mentioned information. Also include information with "Now/Currently" that indicates the current reason for the examination.
    Clinical Indication: The complete clinical question/indication for the request. Greetings/thank you messages can be omitted.
    Foreign Material: All information about foreign material contained in the body, including location description. Only superficial electrodes and similar can be ignored.
    Pneumothorax: Including complete location description, if present.
    Pleural Effusion: Including complete location description, if present.
    Impression: If the report contains an explicit impression/assessment, it should be listed here completely. If the entire text consists of the assessment, this field should repeat all information necessary to answer the clinical question.

    *Output*
    Provide the result in JSON format.

    Pydantic Schema of the Output:

    {template_schema}

    The target format is:

    {generate_minimal_json(load_model_from_schema(template_schema))}
    """

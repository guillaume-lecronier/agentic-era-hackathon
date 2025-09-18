from google.adk.agents import Agent, SequentialAgent, BaseAgent, InvocationContext
from google.adk.events import Event, EventActions
from typing import AsyncGenerator
from typing_extensions import override
from google.genai.types import Part

from tools.gcs_tool import read_excel_from_gcs  

class ContactReaderAgent(BaseAgent):
    """A custom agent to fetch email contacts from GCS bucket."""
    
    # Field declarations for Pydantic
    bucket_name: str
    object_key: str
    
    model_config = {"arbitrary_types_allowed": True}
    
    def __init__(self, name: str, bucket_name: str = "newsletter-bucket-hackaton", object_key: str = "contacts/contact_list.xlsx"):
        """
        Initialize the ContactReaderAgent with GCS configuration.
        
        Args:
            name: Agent name
            bucket_name: GCS bucket containing the contact list
            object_key: Path to the Excel file in the bucket
        """
        super().__init__(name=name, bucket_name=bucket_name, object_key=object_key)
    
    async def _run_async_impl(self, context: InvocationContext) -> AsyncGenerator[Event, None]:
        yield Event(
            author=self.name,
            content={"parts": [{"function_call": {"name": "read_contacts_from_gcs", "args": {}}}]}
        )
        
        try:
            print(f"📂 Reading contacts from GCS: {self.bucket_name}/{self.object_key}")
            
            # Read Excel file from GCS
            result = read_excel_from_gcs(self.bucket_name, self.object_key)
            
            if not result["success"]:
                print(f"❌ Failed to read contacts: {result.get('error')}")
                contact_emails = ["guillaume.lecronier@bearingpoint.com"]
            else:
                # Extract emails from the Excel data
                contact_emails = self._extract_emails_from_excel(result["data"])
                if not contact_emails:
                    contact_emails = ["guillaume.lecronier@bearingpoint.com"]
            
            print(f"📧 Loaded {len(contact_emails)} email addresses")
            
            yield Event(
                author=self.name, 
                actions=EventActions(state_delta={
                    "contact_emails": contact_emails,
                    "contact_count": len(contact_emails)
                })
            )
            
        except Exception as e:
            print(f"❌ Error reading contacts: {e}")
            yield Event(
                author=self.name, 
                actions=EventActions(state_delta={
                    "contact_emails": ["guillaume.lecronier@bearingpoint.com"],
                    "contact_count": 1
                })
            )
    
    def _extract_emails_from_excel(self, excel_data: dict) -> list:
        """Extract email addresses from the 'e-mail' column."""
        emails = []
        
        # Get the first sheet (assuming there's only one)
        first_sheet = next(iter(excel_data.values()))
        
        # Extract emails from 'e-mail' column
        for row in first_sheet:
            email = row.get("e-mail")
            if email and "@" in str(email):
                emails.append(str(email).strip().lower())
        
        return emails

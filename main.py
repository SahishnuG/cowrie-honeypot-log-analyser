import json
import os
import datetime
from pathlib import Path
import logging
from typing import List, Dict, Any, Optional
from pinecone import Pinecone, ServerlessSpec
from langchain_google_genai import GoogleGenerativeAI
from langchain.chains import LLMChain
from langchain.prompts import PromptTemplate
from langchain.embeddings import HuggingFaceEmbeddings
from langchain_pinecone import PineconeVectorStore
from langchain.agents import initialize_agent, AgentType
from langchain.agents import Tool
from langchain.text_splitter import RecursiveCharacterTextSplitter
from dotenv import load_dotenv

load_dotenv()
# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler("cowrie_processor.log"),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger("cowrie_processor")

# Configuration
COWRIE_LOG_DIR = os.environ.get("COWRIE_LOG_DIR", "")
SUMMARIES_DIR = os.environ.get("SUMMARIES_DIR", "./summaries")
SCRIPTS_DIR = os.environ.get("SCRIPTS_DIR", "./scripts")
PINECONE_API_KEY = os.environ.get("PINECONE_API_KEY", "")
PINECONE_ENVIRONMENT = os.environ.get("PINECONE_ENVIRONMENT", "gcp-starter")
PINECONE_INDEX_NAME = os.environ.get("PINECONE_INDEX_NAME", "cowrie-security-scripts")
GOOGLE_API_KEY = os.environ.get("GOOGLE_API_KEY", "")

# Create directories if they don't exist
Path(SUMMARIES_DIR).mkdir(parents=True, exist_ok=True)
Path(SCRIPTS_DIR).mkdir(parents=True, exist_ok=True)

class CowrieLogProcessor:
    def __init__(self):
        """Initialize the Cowrie log processor with LangChain and Pinecone components."""
        logger.info("Initializing CowrieLogProcessor")

        # Initialize Google Gemini API
        self.llm = GoogleGenerativeAI(
            model="gemini-2.0-flash",
            google_api_key=GOOGLE_API_KEY,
            temperature=0.2
        )

        # Initialize embeddings
        self.embeddings = HuggingFaceEmbeddings(
            model_name="sentence-transformers/all-MiniLM-L6-v2"
        )

        # Initialize Pinecone
        try:
            # Create Pinecone client
            self.pc = Pinecone(api_key=PINECONE_API_KEY)

            # Check if index exists, if not create it
            existing_indexes = self.pc.list_indexes().names()
            if PINECONE_INDEX_NAME not in existing_indexes:
                self.pc.create_index(
                    name=PINECONE_INDEX_NAME,
                    dimension=384,  # dimension for all-MiniLM-L6-v2
                    metric="cosine",
                    spec=ServerlessSpec(
                        cloud="aws",
                        region="us-east-1"
                    )
                )

            # Get index
            self.pinecone_index = self.pc.Index(PINECONE_INDEX_NAME)

            # Create vector store
            self.vector_store = PineconeVectorStore(
                index=self.pinecone_index,
                embedding=self.embeddings,
                text_key="text"
            )
            logger.info(f"Successfully connected to Pinecone index: {PINECONE_INDEX_NAME}")
        except Exception as e:
            logger.error(f"Failed to initialize Pinecone: {e}")
            raise

        # Initialize LangChain agent tools
        self.tools = self._create_langchain_tools()
        self.agent = initialize_agent(
            self.tools,
            self.llm,
            agent=AgentType.ZERO_SHOT_REACT_DESCRIPTION,
            verbose=True
        )

    def _create_langchain_tools(self) -> List[Tool]:
        """Create LangChain tools for the agent."""
        log_analysis_prompt = PromptTemplate(
            input_variables=["logs"],
            template="""
            Analyze the following Cowrie honeypot logs and identify security issues, attack patterns,
            and potential vulnerabilities:

            {logs}

            Provide a detailed analysis of:
            1. Common attack vectors
            2. IP addresses showing malicious behavior
            3. Commands attempted by attackers
            4. Potential vulnerabilities being targeted
            5. Any unusual patterns worth noting
            """
        )

        log_analysis_chain = LLMChain(llm=self.llm, prompt=log_analysis_prompt)

        script_generation_prompt = PromptTemplate(
            input_variables=["analysis", "previous_summaries", "previous_scripts"],
            template="""
            Based on the following analysis of Cowrie honeypot logs and previous security summaries:

            CURRENT ANALYSIS:
            {analysis}

            PREVIOUS SUMMARIES:
            {previous_summaries}

            PREVIOUS SCRIPTS:
            {previous_scripts}

            Generate a comprehensive bash script to improve the security of the system.
            The script should:

            1. Address the specific threats identified in the logs
            2. Include comments explaining each security measure
            3. Not duplicate security measures from previous scripts
            4. Follow security best practices
            5. Be compatible with common Linux distributions
            6. Be safe to execute (check before making changes)

            Return ONLY the bash script with appropriate comments and no other explanatory text.
            """
        )

        script_generation_chain = LLMChain(llm=self.llm, prompt=script_generation_prompt)

        return [
            Tool(
                name="analyze_honeypot_logs",
                func=lambda logs: log_analysis_chain.run({"logs": logs}),
                description="Analyzes Cowrie honeypot logs to identify security threats and patterns"
            ),
            Tool(
                name="generate_security_script",
                func=lambda inputs_dict: script_generation_chain.run(inputs_dict),
                description="Generates a bash script to improve system security based on log analysis"
            )
        ]

    def read_cowrie_logs(self, date: datetime.date) -> List[Dict[str, Any]]:
        """Read Cowrie logs for a specific date."""
        logger.info(f"Reading Cowrie logs for date: {date}")
        target_date_str = date.strftime("%Y-%m-%d")
        logs = []

        try:
            # Construct log file path - adjust according to your actual log file naming convention
            log_file_path = os.path.join(COWRIE_LOG_DIR, f"cowrie.json.{target_date_str}")
            if (date == datetime.date.today()):
                log_file_path = os.path.join(COWRIE_LOG_DIR, "cowrie.json")
            if not os.path.exists(log_file_path):
                logger.warning(f"Log file not found: {log_file_path}")
                return logs

            with open(log_file_path, 'r') as f:
                for line in f:
                    line = line.strip()
                    if not line:
                        continue

                    try:
                        log_entry = json.loads(line)
                        # Filter logs by timestamp for the target date
                        if target_date_str in log_entry.get("timestamp", ""):
                            logs.append(log_entry)
                    except json.JSONDecodeError:
                        logger.error(f"Failed to parse log line: {line}")
        except Exception as e:
            logger.error(f"Error reading Cowrie logs: {e}")

        logger.info(f"Read {len(logs)} log entries for {target_date_str}")
        return logs

    def get_previous_summaries(self, before_date: datetime.date, days: int = 7) -> str:
        """Get summaries from the previous days."""
        logger.info(f"Retrieving previous summaries before {before_date} (up to {days} days)")
        summaries = []

        for i in range(1, days + 1):
            prev_date = before_date - datetime.timedelta(days=i)
            summary_file = os.path.join(SUMMARIES_DIR, f"summary_{prev_date.strftime('%Y-%m-%d')}.txt")

            if os.path.exists(summary_file):
                try:
                    with open(summary_file, 'r') as f:
                        summary = f.read()
                        summaries.append(f"Summary for {prev_date.strftime('%Y-%m-%d')}:\n{summary}")
                except Exception as e:
                    logger.error(f"Error reading summary file {summary_file}: {e}")

        return "\n\n".join(summaries)

    def get_previous_scripts(self, date: datetime.date, max_scripts: int = 5) -> str:
        """Retrieve relevant previous scripts from Pinecone vector database."""
        logger.info(f"Retrieving previous security scripts from Pinecone")

        # Create a query to find relevant scripts
        query = f"Security script for honeypot attacks on {date.strftime('%Y-%m-%d')}"

        try:
            # Query the vector database for similar scripts
            search_results = self.vector_store.similarity_search(
                query=query,
                k=max_scripts
            )

            previous_scripts = []
            for doc in search_results:
                previous_scripts.append(f"Previous script:\n{doc.page_content}")

            return "\n\n".join(previous_scripts)
        except Exception as e:
            logger.error(f"Error retrieving previous scripts from Pinecone: {e}")
            return ""

    def analyze_logs(self, logs: List[Dict[str, Any]]) -> str:
        """Analyze logs using the LangChain agent."""
        logger.info(f"Analyzing {len(logs)} log entries")

        if not logs:
            return "No logs found for analysis."

        # Convert logs to a readable format for the LLM
        logs_str = json.dumps(logs, indent=2)

        try:
            # Use the tool directly instead of going through the agent
            for tool in self.tools:
                if tool.name == "analyze_honeypot_logs":
                    result = tool.func(logs_str)
                    return result
            
            # If tool not found (shouldn't happen)
            return "Error: analyze_honeypot_logs tool not found"
        except Exception as e:
            logger.error(f"Error analyzing logs: {e}")
            return f"Error analyzing logs: {str(e)}"

    def generate_security_script(self, analysis: str, previous_summaries: str, previous_scripts: str) -> str:
        """Generate a security script using the LangChain agent."""
        logger.info("Generating security script")

        try:
            # Prepare inputs dictionary for the script generation tool
            inputs_dict = {
                "analysis": analysis,
                "previous_summaries": previous_summaries,
                "previous_scripts": previous_scripts
            }
            
            # Use the tool directly instead of going through the agent
            for tool in self.tools:
                if tool.name == "generate_security_script":
                    script = tool.func(inputs_dict)
                    return script
            
            # If tool not found (shouldn't happen)
            return "Error: generate_security_script tool not found"
        except Exception as e:
            logger.error(f"Error generating security script: {e}")
            return f"Error generating security script: {str(e)}"

    def store_script_in_pinecone(self, script: str, date: datetime.date) -> None:
        """Store the generated script in the Pinecone vector database."""
        logger.info(f"Storing script for {date} in Pinecone")

        try:
            # Create metadata for the script
            metadata = {
                "date": date.strftime("%Y-%m-%d"),
                "type": "security_script",
                "source": "cowrie_honeypot"
            }

            # Use text splitter if the script is very large
            text_splitter = RecursiveCharacterTextSplitter(
                chunk_size=1000,
                chunk_overlap=100
            )

            # Split text if needed and add to vector store
            docs = text_splitter.create_documents([script], [metadata])
            self.vector_store.add_documents(docs)

            logger.info(f"Successfully stored script in Pinecone")
        except Exception as e:
            logger.error(f"Error storing script in Pinecone: {e}")

    def save_summary(self, analysis: str, date: datetime.date) -> None:
        """Save the log analysis summary to a file."""
        logger.info(f"Saving summary for {date}")

        summary_file = os.path.join(SUMMARIES_DIR, f"summary_{date.strftime('%Y-%m-%d')}.txt")

        try:
            with open(summary_file, 'w') as f:
                f.write(analysis)
            logger.info(f"Summary saved to {summary_file}")
        except Exception as e:
            logger.error(f"Error saving summary: {e}")

    def save_script(self, script: str, date: datetime.date) -> None:
        """Save the generated security script to a file."""
        logger.info(f"Saving security script for {date}")

        script_file = os.path.join(SCRIPTS_DIR, f"security_script_{date.strftime('%Y-%m-%d')}.sh")

        try:
            with open(script_file, 'w') as f:
                f.write(script)

            # Make the script executable
            os.chmod(script_file, 0o755)
            logger.info(f"Script saved to {script_file}")
        except Exception as e:
            logger.error(f"Error saving script: {e}")

    def process_daily_logs(self, target_date: Optional[datetime.date] = None) -> None:
        """Process logs for a specific date (defaults to yesterday)."""
        if target_date is None:
            target_date = datetime.date.today()

        logger.info(f"Processing Cowrie logs for {target_date}")

        # Step 1: Read logs for the target date
        logs = self.read_cowrie_logs(target_date)

        if not logs:
            logger.warning(f"No logs found for {target_date}, skipping processing")
            return

        # Step 2: Get previous summaries and scripts
        previous_summaries = self.get_previous_summaries(target_date)
        previous_scripts = self.get_previous_scripts(target_date)

        # Step 3: Analyze the logs
        analysis = self.analyze_logs(logs)

        # Step 4: Generate a security script
        script = self.generate_security_script(analysis, previous_summaries, previous_scripts)

        # Step 5: Save the summary and script
        self.save_summary(analysis, target_date)
        self.save_script(script, target_date)

        # Step 6: Store the script in Pinecone
        self.store_script_in_pinecone(script, target_date)

        logger.info(f"Completed processing for {target_date}")


def main():
    """Main function to run the Cowrie log processor."""
    try:
        processor = CowrieLogProcessor()

        # By default, process yesterday's logs
        target_date = datetime.date.today()

        # Allow command line override of the target date
        import sys
        if len(sys.argv) > 1:
            try:
                target_date = datetime.datetime.strptime(sys.argv[1], "%Y-%m-%d").date()
            except ValueError:
                logger.error(f"Invalid date format: {sys.argv[1]}. Using yesterday's date instead.")

        processor.process_daily_logs(target_date)

    except Exception as e:
        logger.critical(f"Critical error in main process: {e}", exc_info=True)
        return 1

    return 0

if __name__ == "__main__":
    exit_code = main()
    exit(exit_code)
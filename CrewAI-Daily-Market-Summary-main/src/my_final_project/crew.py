import os
import yaml
import logging
import time
from pathlib import Path
from typing import Dict, Any, List, Optional, Type, Callable, TypeVar
from functools import wraps
from datetime import datetime, timedelta
from typing_extensions import ParamSpec

from crewai import Agent, Task, Crew, Process, LLM

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('financial_market_summary.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# Type variables for decorators
T = TypeVar('T')
P = ParamSpec('P')

# Rate limiting configuration
RATE_LIMITS = {
    'tavily': {'calls': 100, 'period': 60},  # 100 calls per minute
    'telegram': {'calls': 20, 'period': 60},  # 20 calls per minute
    'llm': {'calls': 50, 'period': 60},      # 50 calls per minute
}

# Track rate limits
rate_limit_counters = {service: {'count': 0, 'reset_time': time.time() + period} 
                      for service, config in RATE_LIMITS.items() 
                      for period in [config['period']]}

def rate_limited(service: str):
    """Decorator to enforce rate limiting for API calls."""
    def decorator(func: Callable[P, T]) -> Callable[P, T]:
        @wraps(func)
        def wrapper(*args: P.args, **kwargs: P.kwargs) -> T:
            current_time = time.time()
            counter = rate_limit_counters[service]
            
            # Reset counter if period has passed
            if current_time > counter['reset_time']:
                counter['count'] = 0
                counter['reset_time'] = current_time + RATE_LIMITS[service]['period']
            
            # Check if rate limit is exceeded
            if counter['count'] >= RATE_LIMITS[service]['calls']:
                sleep_time = counter['reset_time'] - current_time
                logger.warning(f"Rate limit reached for {service}. Waiting {sleep_time:.1f} seconds...")
                time.sleep(max(1, sleep_time))
                return wrapper(*args, **kwargs)  # Retry after waiting
            
            counter['count'] += 1
            return func(*args, **kwargs)
        return wrapper
    return decorator

def validate_input_output(input_schema: dict = None, output_schema: dict = None):
    """Decorator to validate input and output of agent tasks."""
    def decorator(func: Callable[P, T]) -> Callable[P, T]:
        @wraps(func)
        def wrapper(*args: P.args, **kwargs: P.kwargs) -> T:
            # Validate input
            if input_schema:
                for key, expected_type in input_schema.items():
                    if key in kwargs and not isinstance(kwargs[key], expected_type):
                        raise ValueError(f"Invalid input type for {key}. Expected {expected_type}, got {type(kwargs[key])}")
            
            # Execute function
            result = func(*args, **kwargs)
            
            # Validate output
            if output_schema and result is not None:
                if isinstance(output_schema, type) and not isinstance(result, output_schema):
                    raise ValueError(f"Invalid output type. Expected {output_schema}, got {type(result)}")
                elif isinstance(output_schema, dict) and isinstance(result, dict):
                    for key, expected_type in output_schema.items():
                        if key in result and not isinstance(result[key], expected_type):
                            raise ValueError(f"Invalid output type for {key}. Expected {expected_type}, got {type(result[key])}")
            
            return result
        return wrapper
    return decorator

def retry_on_failure(max_retries: int = 3, backoff_factor: float = 1.0, 
                    exceptions: tuple = (Exception,)):
    """Decorator to retry a function on failure with exponential backoff."""
    def decorator(func: Callable[P, T]) -> Callable[P, T]:
        @wraps(func)
        def wrapper(*args: P.args, **kwargs: P.kwargs) -> T:
            retries = 0
            while retries < max_retries:
                try:
                    return func(*args, **kwargs)
                except exceptions as e:
                    retries += 1
                    if retries == max_retries:
                        logger.error(f"Max retries ({max_retries}) reached. Last error: {str(e)}")
                        raise
                    
                    wait_time = backoff_factor * (2 ** (retries - 1))
                    logger.warning(f"Attempt {retries}/{max_retries} failed. Retrying in {wait_time:.1f}s. Error: {str(e)}")
                    time.sleep(wait_time)
            raise RuntimeError("Should never reach here")
        return wrapper
    return decorator

@retry_on_failure(max_retries=3, backoff_factor=1.0, exceptions=(yaml.YAMLError, FileNotFoundError, IOError))
def load_yaml(file_path: str) -> Dict[str, Any]:
    """Load a YAML file and return its contents as a dictionary.
    
    Args:
        file_path: Path to the YAML file
        
    Returns:
        Dict containing the parsed YAML content
        
    Raises:
        FileNotFoundError: If the file doesn't exist
        yaml.YAMLError: If the YAML is malformed
    """
    if not Path(file_path).exists():
        logger.error(f"YAML file not found: {file_path}")
        raise FileNotFoundError(f"YAML file not found: {file_path}")
        
    with open(file_path, 'r', encoding='utf-8') as f:
        try:
            return yaml.safe_load(f) or {}
        except yaml.YAMLError as e:
            logger.error(f"Error parsing YAML file {file_path}: {str(e)}")
            raise

@validate_input_output(
    input_schema={'agents_config': dict},
    output_schema=dict
)
@retry_on_failure(max_retries=2, backoff_factor=1.0)
def create_agents(agents_config: Dict[str, Any]) -> Dict[str, Agent]:
    """Create Agent instances from configuration.
    
    Args:
        agents_config: Dictionary containing agent configurations
        
    Returns:
        Dictionary mapping agent IDs to Agent instances
        
    Raises:
        ImportError: If an agent class cannot be imported
        AttributeError: If the agent class doesn't exist in the module
        ValueError: If agent configuration is invalid
    """
    if not agents_config:
        logger.warning("No agents configuration provided")
        return {}
    
    agents = {}
    for agent_id, agent_config in agents_config.items():
        try:
            if not all(key in agent_config for key in ['class_path', 'role', 'goal', 'backstory']):
                raise ValueError(f"Missing required fields in agent config for {agent_id}")
                
            # Import the agent class dynamically with error handling
            try:
                module_path, class_name = agent_config['class_path'].rsplit('.', 1)
                module = __import__(module_path, fromlist=[class_name])
                agent_class = getattr(module, class_name)
            except (ImportError, AttributeError) as e:
                logger.error(f"Failed to import agent class {agent_config['class_path']}: {str(e)}")
                raise
            
            # Create agent instance with validation
            agent_instance = agent_class()
            
            # Create a simple tool wrapper for the agent
            from crewai.tools import tool
            
            # Create a closure to capture the agent_instance
            def create_agent_tool(instance, agent_name):
                @tool(f"{agent_name}_execute")
                def agent_execute_tool(**kwargs) -> dict:
                    """Execute the agent's main functionality and return results"""
                    try:
                        result = instance.run(**kwargs)
                        if isinstance(result, dict):
                            return result
                        return {"result": str(result)}
                    except Exception as e:
                        return {"error": f"Error executing {agent_name}: {str(e)}"}
                return agent_execute_tool
            
            agent_tool = create_agent_tool(agent_instance, agent_id)
            
            # Create CrewAI Agent with the tool
            agents[agent_id] = Agent(
                role=agent_config['role'],
                goal=agent_config['goal'],
                backstory=agent_config['backstory'],
                tools=[agent_tool],
                allow_delegation=agent_config.get('allow_delegation', False),
                verbose=agent_config.get('verbose', True)
            )
            
            logger.info(f"Successfully created agent: {agent_id} ({agent_config['role']})")
            
        except Exception as e:
            logger.error(f"Error creating agent {agent_id}: {str(e)}")
            if 'agents' in locals():
                logger.error(f"Partial agents created: {list(agents.keys())}")
            raise
    
    return agents

@validate_input_output(
    input_schema={'tasks_config': dict, 'agents': dict},
    output_schema=list
)
@retry_on_failure(max_retries=2, backoff_factor=1.0)
def create_tasks(tasks_config: Dict[str, Any], agents: Dict[str, Agent]) -> List[Task]:
    """Create Task instances from configuration.
    
    Args:
        tasks_config: Dictionary containing task configurations
        agents: Dictionary of available agents
        
    Returns:
        List of configured Task instances
        
    Raises:
        ValueError: If task configuration is invalid or references non-existent agents
        KeyError: If required fields are missing
    """
    if not tasks_config:
        logger.warning("No tasks configuration provided")
        return []
    
    tasks = {}
    task_instances = []
    
    try:
        # First pass: create all tasks without dependencies
        for task_id, task_config in tasks_config.items():
            try:
                # Validate required fields
                if not all(key in task_config for key in ['description', 'expected_output', 'agent']):
                    raise ValueError(f"Missing required fields in task config for {task_id}")
                
                # Get agent with validation
                agent_id = task_config['agent']
                if agent_id not in agents:
                    raise ValueError(f"Agent '{agent_id}' not found for task '{task_id}'")
                agent = agents[agent_id]
                
                # Prepare context and parameters
                context = []
                if 'input' in task_config and task_config['input']:
                    context.append(str(task_config['input']))
                
                task_kwargs = {
                    'description': task_config['description'],
                    'expected_output': task_config['expected_output'],
                    'agent': agent,
                    'async_execution': task_config.get('async_execution', False),
                    'context': None,  # Don't pass context directly to avoid validation issues
                    'output_file': task_config.get('output_file')
                }
                
                # Add input data to kwargs if it exists
                if 'input' in task_config and task_config['input'] and isinstance(task_config['input'], dict):
                    task_kwargs.update(task_config['input'])
                
                # Create task with context as description if needed
                if context:
                    task_kwargs['description'] = f"{task_kwargs['description']}\n\nContext: {', '.join(context)}"
                
                # Create the task normally - CrewAI will handle execution
                task = Task(**{k: v for k, v in task_kwargs.items() if v is not None})
                
                # Store task with its dependencies
                tasks[task_id] = {
                    'task': task,
                    'deps': task_config.get('dependencies', [])
                }
                
                logger.debug(f"Created task: {task_id}")
                
            except Exception as e:
                logger.error(f"Error creating task {task_id}: {str(e)}")
                raise
        
        # Second pass: set up task dependencies for proper data flow
        ordered_tasks = []
        for task_id, task_info in tasks.items():
            task = task_info['task']
            
            # Set up context from dependencies
            context_tasks = []
            for dep_id in task_info['deps']:
                if dep_id not in tasks:
                    raise ValueError(f"Dependency '{dep_id}' not found for task '{task_id}'")
                context_tasks.append(tasks[dep_id]['task'])
            
            # Set context for proper data flow
            if context_tasks:
                task.context = context_tasks
            
            ordered_tasks.append(task)
        
        return ordered_tasks
        
    except Exception as e:
        logger.error(f"Error in task creation pipeline: {str(e)}")
        if 'tasks' in locals():
            logger.error(f"Partially created tasks: {list(tasks.keys())}")
        raise

@validate_input_output()
@retry_on_failure(max_retries=2, backoff_factor=2.0)
def build_crew(config_dir: str = "src/my_final_project/config") -> Crew:
    """Build and configure the Crew with all agents and tasks.
    
    Args:
        config_dir: Directory containing configuration files
        
    Returns:
        Configured Crew instance ready to execute tasks
        
    Raises:
        FileNotFoundError: If configuration files are missing
        yaml.YAMLError: If configuration files are malformed
        ValueError: If configuration is invalid
    """
    start_time = time.time()
    logger.info("Starting crew build process...")
    
    try:
        # Convert to Path object and validate
        config_path = Path(config_dir)
        if not config_path.exists() or not config_path.is_dir():
            raise FileNotFoundError(f"Configuration directory not found: {config_path}")
        
        # Load configurations with validation
        agents_config_path = config_path / "agents.yaml"
        tasks_config_path = config_path / "tasks.yaml"
        
        if not agents_config_path.exists():
            raise FileNotFoundError(f"Agents configuration file not found: {agents_config_path}")
        if not tasks_config_path.exists():
            raise FileNotFoundError(f"Tasks configuration file not found: {tasks_config_path}")
        
        logger.info("Loading configurations...")
        agents_config = load_yaml(agents_config_path)
        tasks_config = load_yaml(tasks_config_path)
        
        if not agents_config:
            raise ValueError("No agents defined in configuration")
        if not tasks_config:
            raise ValueError("No tasks defined in configuration")
        
        logger.info(f"Creating {len(agents_config)} agents...")
        agents = create_agents(agents_config)
        
        if not agents:
            raise RuntimeError("Failed to create any agents")
        
        logger.info(f"Creating {len(tasks_config)} tasks...")
        tasks = create_tasks(tasks_config, agents)
        
        if not tasks:
            raise RuntimeError("Failed to create any tasks")
        
        logger.info("Assembling crew...")
        
        # Workaround for CrewAI bug: Set a dummy OpenAI API key to bypass validation
        # The actual LLM calls will use Gemini via the LLM configuration
        os.environ["OPENAI_API_KEY"] = "dummy-key-for-crewai-validation"
        
        # Configure the LLM with Gemini directly using the official model name
        llm = LLM(
            model="gemini/gemini-1.5-flash",  # Match the model in .env
            temperature=0.7,
            max_tokens=2000,
            top_p=0.9,
            frequency_penalty=0.1,
            presence_penalty=0.1
        )
        
        crew = Crew(
            agents=list(agents.values()),
            tasks=tasks,
            process=Process.sequential,
            verbose=True,
            memory=False,  # Disable memory to avoid OpenAI embeddings/401s
            step_callback=lambda step: logger.info(f"Step completed: {step}"),
            llm=llm
        )
        
        build_time = time.time() - start_time
        logger.info(f"Crew built successfully in {build_time:.2f} seconds with {len(agents)} agents and {len(tasks)} tasks")
        
        return crew
        
    except Exception as e:
        logger.error(f"Failed to build crew: {str(e)}", exc_info=True)
        raise
    
    finally:
        # Clean up resources if needed
        pass

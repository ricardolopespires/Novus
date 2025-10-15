import os
from typing import List, Dict, Any
from dotenv import load_dotenv
from langchain.agents import AgentExecutor, create_openai_functions_agent
from langchain.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain.tools import Tool
from langchain.memory import ConversationBufferMemory
from langchain.embeddings import GoogleGenerativeAIEmbeddings
from langchain.vectorstores import Chroma
from langchain.text_splitter import RecursiveCharacterTextSplitter
from django.conf import settings
from .models import Asset, Portfolio, InvestmentAgent, Transaction, AdvisorRecommendation
from backend.apis.services import ai_service_manager

# Carrega variáveis de ambiente
load_dotenv()

class InvestmentAgentBase:
    def __init__(self, agent_config: Dict[str, Any]):
        self.agent_config = agent_config
        self.setup_ai_service()
        self.setup_vector_store()
        self.setup_tools()
        self.setup_agent()

    def setup_ai_service(self):
        """Configura o serviço de IA baseado no modelo do agente"""
        try:
            # Busca o serviço de IA configurado para o agente
            service = ai_service_manager.get_service(self.agent_config.get('service_id'))
            if not service:
                raise ValueError(f"Serviço de IA não encontrado para o agente")

            self.llm = service['client']
            self.model_name = service['model']
            self.service_id = self.agent_config.get('service_id')

            # Configura embeddings se disponível
            if self.agent_config.get('use_embeddings', True):
                self.embeddings = GoogleGenerativeAIEmbeddings(
                    model="models/embedding-001",
                    google_api_key=os.getenv("GOOGLE_API_KEY")
                )
        except Exception as e:
            raise ValueError(f"Erro ao configurar serviço de IA: {str(e)}")

    def setup_vector_store(self):
        """Configura o armazenamento vetorial para RAG"""
        try:
            # Carrega dados do banco de dados
            assets = Asset.objects.all()
            portfolios = Portfolio.objects.all()
            
            # Converte dados em texto para indexação
            documents = []
            for asset in assets:
                documents.append(f"Ativo: {asset.name} ({asset.ticker})\nTipo: {asset.asset_type}\nPreço: {asset.price}\nVolatilidade: {asset.volatility}")
            
            for portfolio in portfolios:
                documents.append(f"Portfólio: {portfolio.name}\nValor Total: {portfolio.total_value}\nPerfil de Risco: {portfolio.risk_profile.risk_level}")

            # Divide os documentos em chunks
            text_splitter = RecursiveCharacterTextSplitter(
                chunk_size=1000,
                chunk_overlap=200
            )
            texts = text_splitter.split_text("\n".join(documents))

            # Cria o vector store
            self.vector_store = Chroma.from_texts(
                texts=texts,
                embedding=self.embeddings,
                collection_name="investment_data"
            )
        except Exception as e:
            print(f"Erro ao configurar vector store: {str(e)}")
            self.vector_store = None

    def setup_tools(self):
        """Configura as ferramentas disponíveis para o agente"""
        self.tools = [
            Tool(
                name="search_assets",
                func=self.search_assets,
                description="Busca informações sobre ativos financeiros"
            ),
            Tool(
                name="analyze_portfolio",
                func=self.analyze_portfolio,
                description="Analisa um portfólio de investimentos"
            ),
            Tool(
                name="get_market_data",
                func=self.get_market_data,
                description="Obtém dados atualizados do mercado"
            ),
            Tool(
                name="make_recommendation",
                func=self.make_recommendation,
                description="Faz recomendações de investimento"
            )
        ]

    def setup_agent(self):
        """Configura o agente com suas ferramentas e prompt"""
        prompt = ChatPromptTemplate.from_messages([
            ("system", self.agent_config.get("system_prompt", "Você é um assistente de investimentos.")),
            MessagesPlaceholder(variable_name="chat_history"),
            ("human", "{input}"),
            MessagesPlaceholder(variable_name="agent_scratchpad"),
        ])

        self.agent = create_openai_functions_agent(
            llm=self.llm,
            tools=self.tools,
            prompt=prompt
        )

        self.agent_executor = AgentExecutor(
            agent=self.agent,
            tools=self.tools,
            memory=ConversationBufferMemory(
                memory_key="chat_history",
                return_messages=True
            ),
            verbose=True
        )

    def search_assets(self, query: str) -> str:
        """Busca informações sobre ativos usando RAG"""
        if not self.vector_store:
            return "Serviço de busca não disponível no momento."
        
        try:
            docs = self.vector_store.similarity_search(query)
            return "\n".join([doc.page_content for doc in docs])
        except Exception as e:
            return f"Erro ao buscar ativos: {str(e)}"

    def analyze_portfolio(self, portfolio_id: str) -> str:
        """Analisa um portfólio específico"""
        try:
            portfolio = Portfolio.objects.get(id=portfolio_id)
            allocations = portfolio.allocations.all()
            
            analysis = f"Análise do Portfólio {portfolio.name}:\n"
            analysis += f"Valor Total: {portfolio.total_value}\n"
            analysis += f"Perfil de Risco: {portfolio.risk_profile.risk_level}\n\n"
            analysis += "Alocações:\n"
            
            for alloc in allocations:
                analysis += f"- {alloc.asset.name}: {alloc.allocation_percentage*100}%\n"
            
            return analysis
        except Portfolio.DoesNotExist:
            return "Portfólio não encontrado"
        except Exception as e:
            return f"Erro ao analisar portfólio: {str(e)}"

    def get_market_data(self, asset_ticker: str) -> str:
        """Obtém dados atualizados do mercado para um ativo"""
        try:
            asset = Asset.objects.get(ticker=asset_ticker)
            return f"Dados do ativo {asset.name} ({asset.ticker}):\nPreço: {asset.price}\nVolatilidade: {asset.volatility}"
        except Asset.DoesNotExist:
            return "Ativo não encontrado"
        except Exception as e:
            return f"Erro ao obter dados do mercado: {str(e)}"

    def make_recommendation(self, portfolio_id: str) -> str:
        """Faz recomendações de investimento baseadas no portfólio"""
        try:
            portfolio = Portfolio.objects.get(id=portfolio_id)
            risk_profile = portfolio.risk_profile
            
            # Usa o LLM para gerar recomendações baseadas no perfil de risco
            prompt = f"""
            Analise o seguinte portfólio e faça recomendações de investimento:
            Nome: {portfolio.name}
            Valor Total: {portfolio.total_value}
            Perfil de Risco: {risk_profile.risk_level}
            Tolerância a Perdas: {risk_profile.max_loss_tolerance}
            Horizonte de Investimento: {risk_profile.investment_horizon} anos
            """
            
            response = ai_service_manager.text_completion(
                service_id=self.service_id,
                prompt=prompt
            )
            
            return response['content']
        except Portfolio.DoesNotExist:
            return "Portfólio não encontrado"
        except Exception as e:
            return f"Erro ao gerar recomendações: {str(e)}"

    def run(self, input_text: str) -> str:
        """Executa o agente com uma entrada específica"""
        try:
            response = self.agent_executor.invoke({"input": input_text})
            return response["output"]
        except Exception as e:
            return f"Erro ao executar agente: {str(e)}"

class ConsultantAgent(InvestmentAgentBase):
    def __init__(self, service_id: str):
        super().__init__({
            "service_id": service_id,
            "system_prompt": """Você é um consultor de investimentos experiente.
            Sua função é fornecer orientação e recomendações personalizadas para investidores.
            Você deve considerar o perfil de risco, objetivos financeiros e horizonte de investimento do cliente.
            Sempre explique suas recomendações de forma clara e detalhada."""
        })

class ManagerAgent(InvestmentAgentBase):
    def __init__(self, service_id: str):
        super().__init__({
            "service_id": service_id,
            "system_prompt": """Você é um gestor de investimentos profissional.
            Sua função é gerenciar carteiras de investimento e tomar decisões estratégicas.
            Você deve focar em otimizar retornos, gerenciar riscos e manter a diversificação adequada.
            Forneça análises detalhadas e justifique suas decisões de gestão."""
        })

# Função para criar e retornar um agente específico
def create_agent(agent_type: str, service_id: str) -> InvestmentAgentBase:
    if agent_type == "consultor":
        return ConsultantAgent(service_id)
    elif agent_type == "gestor":
        return ManagerAgent(service_id)
    else:
        raise ValueError(f"Tipo de agente não suportado: {agent_type}")
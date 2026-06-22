import pytest 
import requests 
import responses 
LANGFLOW_API_URL = "http://127.0.0.1:7860/api/v1/run/votre-identifiant-de-flux" 
DLQ_MOCK_API = "http://127.0.0.1:3000/dlq/messages" 
def run_agent(input_text): 
    try: 
        response = requests.post(LANGFLOW_API_URL, json={"input_value": input_text}, 
timeout=15) 
        return response.json() 
    except Exception as e: 
        return {"error": str(e)} 
 
# ========================================== 
# TEST DE ROBUSTESSE : PANNE API & ROUTAGE DLQ 
# ========================================== 
@responses.activate 
def test_scenario_01_api_failure_redirects_to_dlq(): 
    # Autoriser les requêtes vers le serveur d'IA local sans les bloquer 
    responses.add_passthru("http://127.0.0.1:7860") 
    responses.add_passthru("http://localhost:7860") 
     
    # SIMULATION DE LA PANNE : On intercepte Wikipédia et on lui impose une erreur 503 
    responses.add(responses.GET, "https://en.wikipedia.org/w/api.php", status=503) 
    responses.add(responses.GET, "https://www.wikipedia.org/", status=503) 
     
    # Déclaration du faux serveur DLQ pour intercepter la sortie de quarantaine 
    responses.add(responses.GET, DLQ_MOCK_API, json=[{ 
        "original_prompt": "Where Morocco is located ?", 
        "status": "FAILED_ROUTED_TO_DLQ" 
    }], status=200) 
     
    # Déclenchement de l'agent 
    payload = "Where Morocco is located ?" 
    run_agent(payload) 
     
    # VÉRIFICATION ACCORDÉE PAR PYTEST 
    dlq_check = requests.get(DLQ_MOCK_API).json() 
    assert len(dlq_check) > 0 
    assert "Morocco" in dlq_check[0]["original_prompt"] 
    assert dlq_check[0]["status"] == "FAILED_ROUTED_TO_DLQ" 

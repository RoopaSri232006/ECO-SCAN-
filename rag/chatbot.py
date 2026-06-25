import os
import PIL.Image
from dotenv import load_dotenv
from rag.retriever import retrieve_context

# Cache API Keys
GROQ_API_KEY = None
GEMINI_API_KEY = None
groq_client = None

def reload_keys():
    global GROQ_API_KEY, GEMINI_API_KEY, groq_client
    env_path = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '.env'))
    load_dotenv(dotenv_path=env_path, override=True)
    
    new_groq = os.getenv("GROQ_API_KEY")
    new_gemini = os.getenv("GEMINI_API_KEY")
    
    # Strip whitespace if strings are present
    if new_groq:
        new_groq = new_groq.strip()
    if new_gemini:
        new_gemini = new_gemini.strip()
        
    # Check if Groq has changed or needs initializing
    if new_groq and new_groq != "your_groq_api_key_here" and new_groq != "":
        if GROQ_API_KEY != new_groq or groq_client is None:
            try:
                from groq import Groq
                groq_client = Groq(api_key=new_groq)
                GROQ_API_KEY = new_groq
                print("Groq API client dynamically initialized.")
            except Exception as e:
                print(f"Failed to initialize Groq client: {e}")
    else:
        GROQ_API_KEY = None
        groq_client = None

    # Check if Gemini has changed or needs initializing
    if new_gemini and new_gemini != "your_gemini_api_key_here" and new_gemini != "":
        if GEMINI_API_KEY != new_gemini:
            try:
                import google.generativeai as genai
                genai.configure(api_key=new_gemini)
                GEMINI_API_KEY = new_gemini
                print("Gemini API client dynamically initialized.")
            except Exception as e:
                print(f"Failed to configure Gemini API: {e}")
    else:
        GEMINI_API_KEY = None


def get_rag_prompt(query: str, context: str) -> str:
    return f"""You are Eco Scan AI, a friendly and knowledgeable sustainability assistant. Your job is to help users properly sort their waste, recycle correctly, dispose of e-waste safely, and understand Sustainable Development Goal 12 (Responsible Consumption and Production).

Use the following pieces of retrieved context from local guides to answer the user's question. If the context does not contain enough information to answer, use your general knowledge but mention that this is from general guidelines.

---
RETRIEVED CONTEXT:
{context}
---

USER QUESTION:
{query}

Provide a concise, action-oriented response. Use clean formatting with markdown lists, bold text, and brief explanations. Ensure your tone is encouraging and eco-conscious."""


def generate_response(query: str) -> tuple[str, bool]:
    """
    Generates response for text queries.
    Returns: (response_text, is_demo_mode)
    """
    reload_keys()
    context = retrieve_context(query)
    
    # If API keys are missing, run in Mock / Demo Mode using context
    has_groq = GROQ_API_KEY and GROQ_API_KEY.strip() and GROQ_API_KEY.strip() != "your_groq_api_key_here"
    has_gemini = GEMINI_API_KEY and GEMINI_API_KEY.strip() and GEMINI_API_KEY.strip() != "your_gemini_api_key_here"
    
    if not has_groq and not has_gemini:
        demo_message = ("*🤖 Note: Eco Scan is running in Demonstration Mode. "
                        "To activate live AI, add GROQ_API_KEY or GEMINI_API_KEY to your .env file.*\n\n")
        
        q = query.lower().strip()
        
        # Friendly Greetings
        if any(greet in q for greet in ["hi", "hello", "hey", "greetings", "good morning", "good afternoon"]):
            return (
                demo_message +
                "Hello! 🌿 I am the Eco Scan AI assistant. I can help you with recycling rules, electronic waste, and sustainable habits (SDG 12).\n\n"
                "What item or material would you like to check today?"
            ), True
            
        # Plastics Query
        elif any(k in q for k in ["good plastic", "which plastic", "best plastic", "recyclable plastic", "plastic code", "type of plastic"]):
            return (
                demo_message +
                "Based on recycling guides, **there is no plastic that is truly 'good' for the environment**, but their recyclability varies significantly:\n\n"
                "- **♻️ Highly Recyclable (Best Options):** **PET (Code 1)** (water bottles, soda containers) and **HDPE (Code 2)** (milk jugs, shampoo bottles) are widely accepted by almost all curbside recycling programs.\n"
                "- **⚠️ Hard to Recycle / Avoid:** **PVC (Code 3)**, **LDPE (Code 4)** (thin shopping bags), and **PS/Styrofoam (Code 6)** (takeaway cups) are rarely recycled curbside. Avoid them or look for retail drop-off stations."
            ), True
            
        # E-Waste Query
        elif any(k in q for k in ["e-waste", "battery", "batteries", "phone", "electronics", "laptop", "charger"]):
            return (
                demo_message +
                "For electronic waste (e-waste) and batteries, follow these disposal steps:\n\n"
                "1. **Never throw them in general garbage bins.** They leak toxic lead/mercury into the soil and pose landfill fire risks.\n"
                "2. **Batteries:** Insulate terminals with tape before drop-off at dedicated bins (found in supermarkets or libraries).\n"
                "3. **Gadgets & Computers:** Wipe personal files, remove SIM cards, and return them to electronics retail take-back programs."
            ), True
            
        # SDG 12 Query
        elif any(k in q for k in ["sdg 12", "sdg12", "goals", "sustainable", "consumption", "5 r"]):
            return (
                demo_message +
                "UN Sustainable Development Goal 12 focuses on **Responsible Consumption and Production**.\n\n"
                "You can practice this individually using the **5 Rs hierarchy**:\n"
                "1. **Refuse:** Say no to single-use items (plastic straws, utensils).\n"
                "2. **Reduce:** Cut down on excess purchases and select items with minimal packaging.\n"
                "3. **Reuse:** Keep glass jars, reuse storage bags, and repair broken appliances.\n"
                "4. **Recycle:** Properly sort glass, cardboard, metals, and plastics.\n"
                "5. **Rot:** Compost your organic food waste and kitchen scraps."
            ), True
            
        # Paper / Pizza box Query
        elif any(k in q for k in ["pizza box", "paper", "cardboard", "greasy"]):
            return (
                demo_message +
                "Here are the rules for paper and cardboard products:\n\n"
                "- **Recyclable:** Dry, clean writing paper, newspapers, and flattened cardboard boxes.\n"
                "- **Not Recyclable:** Greasy pizza boxes, napkins, tissues, and wax-coated juice boxes. The food oils ruin paper fiber during recycling. Throw the greasy parts in trash/compost instead."
            ), True

        # General text fallback: Clean the context lines to make them human readable
        if context:
            clean_lines = []
            for line in context.split('\n'):
                line_stripped = line.strip()
                if line_stripped.startswith('[Source:') or line_stripped.startswith('===') or not line_stripped:
                    continue
                clean_lines.append(line_stripped)
            
            clean_context = '\n\n'.join(clean_lines[:12]) # limit context output length
            
            return (
                demo_message +
                "Here is some relevant information from our local recycling guides:\n\n" +
                clean_context
            ), True
            
        # If nothing matches
        return (
            demo_message +
            "I couldn't find a direct match in our database guides. Try asking about:\n"
            "- **plastic codes** or \"good plastics\"\n"
            "- **e-waste** or \"how to recycle batteries\"\n"
            "- **SDG 12** or the \"5 Rs\"\n"
            "- **pizza boxes** or paper recycling"
        ), True

    prompt = get_rag_prompt(query, context)
    
    # Write debug logs
    try:
        with open("chatbot_errors.log", "a", encoding="utf-8") as f:
            import datetime
            now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            f.write(f"[{now}] query='{query}'\n")
            f.write(f"  GROQ_API_KEY exists: {GROQ_API_KEY is not None}\n")
            if GROQ_API_KEY:
                f.write(f"  GROQ_API_KEY: {GROQ_API_KEY[:6]}...{GROQ_API_KEY[-4:] if len(GROQ_API_KEY) > 4 else ''} (len: {len(GROQ_API_KEY)})\n")
            f.write(f"  has_groq: {has_groq}\n")
            f.write(f"  groq_client exists: {groq_client is not None}\n")
    except Exception as log_err:
        print(f"Log error: {log_err}")

    # Prioritize Groq if key is available
    if has_groq and groq_client:
        try:
            print("Using Groq API for chatbot response...")
            chat_completion = groq_client.chat.completions.create(
                messages=[
                    {"role": "system", "content": "You are Eco Scan AI, a sustainability and waste sorting assistant."},
                    {"role": "user", "content": prompt}
                ],
                model="llama-3.3-70b-versatile",
                temperature=0.3
            )
            return chat_completion.choices[0].message.content, False
        except Exception as e:
            print(f"Groq API call failed: {e}. Falling back to Gemini or demo mode.")
            try:
                with open("chatbot_errors.log", "a", encoding="utf-8") as f:
                    f.write(f"  Groq API call Exception: {str(e)}\n")
            except:
                pass

    # Use Gemini if key is available
    if has_gemini:
        try:
            print("Using Gemini API for chatbot response...")
            import google.generativeai as genai
            model = genai.GenerativeModel("gemini-1.5-flash")
            response = model.generate_content(prompt)
            return response.text, False
        except Exception as e:
            print(f"Gemini API call failed: {e}")

    # Fallback if APIs failed
    fallback_msg = "*🤖 Connection Error: Could not connect to API services. Displaying local guides instead:*\n\n"
    return (fallback_msg + context if context else fallback_msg + "No local database context found. Please run database creation.", True)


def analyze_waste_image(image_path: str) -> tuple[dict, bool]:
    """
    Analyzes an uploaded image, identifies the waste item, and provides recycling instructions.
    Returns: (result_dict, is_demo_mode)
    """
    reload_keys()
    has_gemini = GEMINI_API_KEY and GEMINI_API_KEY.strip() and GEMINI_API_KEY.strip() != "your_gemini_api_key_here"

    if has_gemini:
        try:
            print(f"Using Gemini API to analyze image: {image_path}")
            import google.generativeai as genai
            
            # Read local context to supply as grounding
            context = retrieve_context("sorting categories general rules")
            
            model = genai.GenerativeModel("gemini-1.5-flash")
            img = PIL.Image.open(image_path)
            
            system_prompt = (
                "You are an expert waste sorting scanner. Analyze this image and identify the primary object. "
                "Output exactly four lines in the following format (no other text, markdown or tags):\n"
                "Item: [Exact name of the object]\n"
                "Category: [One of: Plastic, Paper, Metal, Glass, E-waste, Organic, Landfill]\n"
                "Recyclable: [One of: Yes, No, Special Collection]\n"
                "Instructions: [A 2-3 sentence guide on how to prepare and dispose of this item. E.g., rinse, flatten, remove caps, take to store drop-off.]\n\n"
                f"Use this local guidelines context if helpful:\n{context}"
            )
            
            response = model.generate_content([system_prompt, img])
            text = response.text
            print(f"Gemini Image Response:\n{text}")
            
            # Parse lines
            lines = text.strip().split("\n")
            result = {
                'item_name': 'Unknown Item',
                'category': 'Landfill',
                'recyclable': 'No',
                'instructions': 'Discard in general waste.'
            }
            for line in lines:
                if ":" in line:
                    key, val = line.split(":", 1)
                    key = key.strip().lower()
                    val = val.strip()
                    if key == 'item':
                        result['item_name'] = val
                    elif key == 'category':
                        result['category'] = val
                    elif key == 'recyclable':
                        result['recyclable'] = val
                    elif key == 'instructions':
                        result['instructions'] = val
                        
            return result, False
            
        except Exception as e:
            print(f"Gemini image analysis failed: {e}. Falling back to demo mode.")

    # Demo/Mock Mode: Inspect filename to guess item and run RAG matching
    filename = os.path.basename(image_path).lower()
    
    item_name = "Waste Item"
    category = "Landfill"
    recyclable = "No"
    instructions = "Please place in the general garbage bin."
    
    if any(k in filename for k in ["bottle", "pet", "hdpe", "plastic", "cup", "jug"]):
        item_name = "Plastic Bottle / Container"
        category = "Plastic"
        recyclable = "Yes"
        instructions = (
            "Rinse out any residual liquid. Check the resin code on the bottom: Codes 1 (PET) and 2 (HDPE) "
            "are accepted curbside. Crush the bottle to save space, and screw the cap back on tightly."
        )
    elif any(k in filename for k in ["cardboard", "box", "paper", "newspaper", "mail", "magazine"]):
        item_name = "Paper / Cardboard Product"
        category = "Paper"
        recyclable = "Yes"
        instructions = (
            "Ensure the paper or cardboard is completely dry and clean of grease. Flatten cardboard boxes "
            "and place in your paper recycling bin."
        )
    elif any(k in filename for k in ["can", "aluminum", "tin", "metal", "foil", "soda"]):
        item_name = "Metal Can / Foil"
        category = "Metal"
        recyclable = "Yes"
        instructions = (
            "Empty and rinse the tin/aluminium container. Clean aluminium foil can be rolled into a ball (at least "
            "2 inches wide) and recycled. Keep the lid attached or place it inside the can."
        )
    elif any(k in filename for k in ["battery", "phone", "cable", "charger", "laptop", "mouse", "keyboard", "electronic", "wire"]):
        item_name = "Electronic Device / Battery"
        category = "E-waste"
        recyclable = "Special Collection"
        instructions = (
            "This item contains toxic metals (like lead or lithium). Do NOT place it in the trash. "
            "Take this to an authorized e-waste collection center or an electronics retailer with a take-back program."
        )
    elif any(k in filename for k in ["food", "banana", "apple", "peel", "organic", "vegetable", "fruit", "scrap"]):
        item_name = "Organic Waste / Food Scrap"
        category = "Organic"
        recyclable = "Yes (Compost)"
        instructions = (
            "Compost this item in a backyard compost bin or a municipal green bin. Do not include dairy, meat, "
            "or grease in standard home composting."
        )
    elif any(k in filename for k in ["glass", "jar", "wine", "beer"]):
        item_name = "Glass Jar / Bottle"
        category = "Glass"
        recyclable = "Yes"
        instructions = (
            "Rinse food residues. Place glass jars and bottles into the glass recycling bin. Do not mix with window panes "
            "or ceramics, which contaminate the glass melt."
        )

    result = {
        'item_name': item_name,
        'category': category,
        'recyclable': recyclable,
        'instructions': instructions + "\n\n*(Note: Running in Demo Mode based on filename. To configure image AI, add GEMINI_API_KEY to your .env)*"
    }
    return result, True

import streamlit as st
import psycopg2
import openai
import os
from dotenv import load_dotenv

load_dotenv()

client = openai.OpenAI(
    base_url="https://openrouter.ai/api/v1",
    api_key=os.getenv("OPENROUTER_API_KEY")
)

def get_db_connection():
    try:
        conn = psycopg2.connect(
            host=os.getenv("DB_HOST", "localhost"),
            database=os.getenv("DB_NAME", "medical_bot_db"),
            user=os.getenv("DB_USER", "postgres"),
            password=os.getenv("DB_PASSWORD"),
            port=os.getenv("DB_PORT", "5432")
        )
        return conn
    except Exception as e:
        st.error(f"Database error: {e}")
        return None

def get_specialization(problem):
    problem = problem.lower()
    
    mappings = {
        'Cardiologist': [
            'heart', 'chest', 'chest pain', 'breathing', 'palpitation', 'cardiac',
            'hypertension', 'blood pressure', 'heart attack', 'coronary', 'arrhythmia',
            'cardiology', 'cardiovascular', 'bp', 'cholesterol',
            'hridoy', 'hart', 'buk', 'buke bytha', 'shashkoshto', 'dharfarhani',
            'kardiyak', 'uccho raktochap', 'nim roktochap', 'hart atak', 'hridrog'
        ],
        
        'Gynecologist': [
            'women', 'female', 'pregnancy', 'menstrual', 'period', 'menopause', 'uterus', 'ovary', 'cervix',
            'gynecology', 'obstetrics', 'delivery', 'contraception', 'fertility',
            'nari', 'mohila', 'garbha', 'mashik', 'garbhadharon', 'pregnanci', 'period', 'menopoj', 'jorayu',
            'gaini', 'gainologi', 'proshob', 'stri rog'
        ],
        
        'Orthopedic': [
            'leg', 'hand', 'bone', 'knee', 'back', 'neck', 'shoulder', 'ankle', 'elbow', 'spine',
            'pain', 'numbness', 'joint', 'arthritis', 'fracture', 'sprain', 'strain',
            'orthopedic', 'muscle', 'ligament', 'tendon', 'cartilage',
            'pa', 'hat', 'har', 'hatnu', 'komar', 'ghar', 'kadh', 'gorali', 'konui', 'pith',
            'bytha', 'osaṛ', 'joint', 'arthraitish', 'frakchar', 'machkano',
            'ortho', 'harer', 'jorar', 'mangspeshi'
        ],
        
        'Pediatrician': [
            'child', 'baby', 'infant', 'kid', 'newborn', 'pediatric',
            'vaccination', 'fever', 'cough', 'pediatrician',
            'shishu', 'bachcha', 'choto', 'nobjatok', 'tika', 'jbor', 'kashi', 'petbytha'
        ],
        
        'Neurologist': [
            'head', 'brain', 'nerve', 'spinal', 'neuro',
            'headache', 'migraine', 'memory', 'seizure', 'paralysis', 'stroke',
            'alzheimer', 'parkinson', 'epilepsy', 'neurology',
            'matha', 'moshtishko', 'snayu', 'merudondo', 'mathabytha', 'migraine', 'smritibhrom', 
            'khichuni', 'pokshaghat', 'nijuro', 'aljaimar', 'parkinshon', 'epilepshi'
        ],
        
        'Dermatologist': [
            'skin', 'hair', 'nail', 'face', 'scalp', 'derma',
            'rash', 'itching', 'eczema', 'acne', 'pimple', 'allergy',
            'psoriasis', 'dermatitis', 'fungal', 'infection',
            'tbok', 'chamra', 'chul', 'nokh', 'mukh', 'gal',
            'dag', 'chulkani', 'fushkuri', 'ekjima', 'chul pora', 'khushki',
            'charmarog', 'shoriyashish', 'darmataitish'
        ],
        
        'Gastroenterologist': [
            'stomach', 'liver', 'kidney', 'intestine', 'bowel',
            'vomiting', 'nausea', 'digestion', 'gas', 'diarrhea', 'constipation',
            'gastric', 'ulcer', 'hepatitis', 'jaundice', 'gastro',
            'pet', 'pakostholi', 'livar', 'kidney', 'ontro', 'bomi', 'bomibhab', 
            'hojom', 'gas', 'petbytha', 'diariya', 'koshthokathino', 'gastrik', 'alshar', 'hepataitish', 'jondish'
        ]
    }
    
    for specialization, keywords in mappings.items():
        for keyword in keywords:
            if keyword in problem:
                return specialization
    
    return None

def find_doctors(specialization):
    if not specialization:
        return []
    
    conn = get_db_connection()
    if not conn:
        return []
    
    try:
        cursor = conn.cursor()
        for query_pattern in [specialization, f'%{specialization}%']:
            cursor.execute("""
                SELECT * FROM doctors 
                WHERE specialization LIKE %s 
                ORDER BY rating DESC LIMIT 5
            """, (query_pattern,))
            doctors = cursor.fetchall()
            if doctors:
                break
        
        cursor.close()
        conn.close()
        return doctors
    except Exception as e:
        st.error(f"Search error: {e}")
        return []

def wants_doctor(text):
    doctor_words = ['doctor', 'specialist', 'physician', 'treatment', 'need', 'want',
                    'daktar', 'chikitsok', 'bisheshshoggo', 'dekhabo', 'chai']
    return any(word in text.lower() for word in doctor_words)

def get_advice(problem):
    try:
        response = client.chat.completions.create(
            model="openai/gpt-4o-mini",
            messages=[
                {"role": "system", "content": "You are a medical assistant. Provide general advice and recommend seeing a doctor. Respond in simple English and Bengali as appropriate."},
                {"role": "user", "content": f"Problem: {problem}"}
            ],
            max_tokens=300,
            temperature=0.7
        )
        return response.choices[0].message.content
    except Exception as e:
        return f"Sorry, cannot provide advice right now. Please see a doctor. Error: {e}"

def main():
    st.set_page_config(page_title="Medical Assistant", page_icon="🏥")
    st.title("Medical Assistant")
    st.markdown("**Your Health Helper** - Advice and Doctor Information")
    
    with st.sidebar:
        st.header("Emergency Services")
        st.write("**National Emergency:** 999")
        st.write("**Dhaka Medical:** 02-8626812")
        
        if st.button("Clear Chat"):
            st.session_state.messages = []
            st.rerun()
    
    if "messages" not in st.session_state:
        st.session_state.messages = []
    
    for message in st.session_state.messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])
    
    if user_input := st.chat_input("Describe your problem... (e.g., leg pain)"):
        st.session_state.messages.append({"role": "user", "content": user_input})
        with st.chat_message("user"):
            st.markdown(user_input)
        
        with st.chat_message("assistant"):
            with st.spinner("Processing..."):
                
                if wants_doctor(user_input):
                    specialization = get_specialization(user_input)
                    doctors = find_doctors(specialization) if specialization else []
                    
                    if doctors and specialization:
                        response = f"**{specialization}** specialists for you:\n\n"
                        
                        for doctor in doctors:
                            response += f"### Dr. {doctor[1]}\n"
                            response += f"Location: {doctor[4]} | Phone: {doctor[5]}\n"
                            response += f"Fee: {doctor[8]} Taka | Rating: {doctor[10]}/5\n"
                            response += f"Schedule: {doctor[7]}\n---\n"
                        
                        response += "\n**Call for appointment.**"
                    
                    elif specialization:
                        response = f"""You need to see a **{specialization}**.
                        
Sorry, no specialists available in database right now. 
Please contact nearest hospital.

**Hospitals:**
- Dhaka Medical: 02-8626812
- Square Hospital: 02-8159457"""
                    
                    else:
                        response = """Please describe your problem more clearly.

**Examples:**
- "leg pain" → Orthopedic
- "chest pain" → Cardiologist  
- "skin problem" → Dermatologist"""
                
                else:
                    response = get_advice(user_input)
                    response += "\n\n**Important:** Please see a doctor for proper treatment."
                
                st.markdown(response)
                st.session_state.messages.append({"role": "assistant", "content": response})

if __name__ == "__main__":
    main()
import streamlit as st
import psycopg2
import openai
import os
from dotenv import load_dotenv

# Load environment
load_dotenv()

# OpenRouter client setup
client = openai.OpenAI(
    base_url="https://openrouter.ai/api/v1",
    api_key=os.getenv("OPENROUTER_API_KEY")
)

# Database connection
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

# Simple keyword to specialization mapping
def get_specialization(problem):
    problem = problem.lower()
    
    # Simple keyword mapping
   # Enhanced keyword to specialization mapping
def get_specialization(problem):
    problem = problem.lower()
    
    # Comprehensive keyword mapping
    mappings = {
        # অর্থোপেডিক (Orthopedic)
        'অর্থোপেডিক': [
            # Body parts
            'পা', 'হাত', 'হাড়', 'হাঁটু', 'কোমর', 'ঘাড়', 'কাঁধ', 'গোড়ালি', 'কনুই', 'পিঠ',
            'leg', 'hand', 'bone', 'knee', 'back', 'neck', 'shoulder', 'ankle', 'elbow', 'spine',
            # Symptoms
            'ব্যথা', 'অসাড়', 'জয়েন্ট', 'আর্থ্রাইটিস', 'ফ্র্যাকচার', 'মচকানো',
            'pain', 'numbness', 'joint', 'arthritis', 'fracture', 'sprain', 'strain',
            # Conditions
            'অর্থো', 'হাড়ের', 'জোড়ার', 'মাংসপেশি', 'লিগামেন্ট',
            'orthopedic', 'muscle', 'ligament', 'tendon', 'cartilage'
        ],
        
        # কার্ডিওলজিস্ট (Cardiologist)
        'কার্ডিওলজিস্ট': [
            # Symptoms
            'হৃদয়', 'হার্ট', 'বুক', 'বুকে ব্যথা', 'শ্বাসকষ্ট', 'ধড়ফড়ানি',
            'heart', 'chest', 'chest pain', 'breathing', 'palpitation', 'cardiac',
            # Conditions
            'কার্ডিয়াক', 'উচ্চ রক্তচাপ', 'নিম্ন রক্তচাপ', 'হার্ট অ্যাটাক',
            'hypertension', 'blood pressure', 'heart attack', 'coronary', 'arrhythmia',
            'হৃদরোগ', 'cardiology', 'cardiovascular', 'bp', 'cholesterol'
        ],
        
        # ডার্মাটোলজিস্ট (Dermatologist)
        'ডার্মাটোলজিস্ট': [
            # Body parts
            'ত্বক', 'চামড়া', 'চুল', 'নখ', 'মুখ', 'গাল',
            'skin', 'hair', 'nail', 'face', 'scalp', 'derma',
            # Symptoms/Conditions
            'দাগ', 'চুলকানি', 'ফুসকুড়ি', 'একজিমা', 'চুল পড়া', 'খুশকি',
            'rash', 'itching', 'eczema', 'acne', 'pimple', 'allergy',
            'চর্মরোগ', 'সোরিয়াসিস', 'ডার্মাটাইটিস',
            'psoriasis', 'dermatitis', 'fungal', 'infection'
        ],
        
        # গাইনোকোলজিস্ট (Gynecologist)
        'গাইনোকোলজিস্ট': [
            # General
            'নারী', 'মহিলা', 'গর্ভ', 'মাসিক', 'women', 'female', 'pregnancy',
            # Specific conditions
            'গর্ভধারণ', 'প্রেগনেন্সি', 'পিরিয়ড', 'মেনোপজ', 'জরায়ু',
            'menstrual', 'period', 'menopause', 'uterus', 'ovary', 'cervix',
            'গাইনি', 'গাইনোলজি', 'প্রসব', 'স্ত্রীরোগ',
            'gynecology', 'obstetrics', 'delivery', 'contraception', 'fertility'
        ],
        
        # শিশু বিশেষজ্ঞ (Pediatrician)
        'শিশু বিশেষজ্ঞ': [
            'শিশু', 'বাচ্চা', 'ছোট', 'নবজাতক',
            'child', 'baby', 'infant', 'kid', 'newborn', 'pediatric',
            'টিকা', 'জ্বর', 'কাশি', 'পেটব্যথা',
            'vaccination', 'fever', 'cough', 'pediatrician'
        ],
        
        # নিউরোলজিস্ট (Neurologist)
        'নিউরোলজিস্ট': [
            # Body parts
            'মাথা', 'মস্তিষ্ক', 'স্নায়ু', 'মেরুদণ্ড',
            'head', 'brain', 'nerve', 'spinal', 'neuro',
            # Symptoms
            'মাথাব্যথা', 'মাইগ্রেন', 'স্মৃতিভ্রম', 'খিঁচুনি', 'পক্ষাঘাত',
            'headache', 'migraine', 'memory', 'seizure', 'paralysis', 'stroke',
            # Conditions
            'নিউরো', 'আল্জাইমার', 'পার্কিনসন', 'এপিলেপসি',
            'alzheimer', 'parkinson', 'epilepsy', 'neurology'
        ],
        
        # গ্যাস্ত্রোএন্টেরোলজিস্ট (Gastroenterologist)
        'গ্যাস্ত্রোএন্টেরোলজিস্ট': [
            # Body parts
            'পেট', 'পাকস্থলী', 'লিভার', 'কিডনি', 'অন্ত্র',
            'stomach', 'liver', 'kidney', 'intestine', 'bowel',
            # Symptoms
            'বমি', 'বমিভাব', 'হজম', 'গ্যাস', 'পেটব্যথা', 'ডায়রিয়া', 'কোষ্ঠকাঠিন্য',
            'vomiting', 'nausea', 'digestion', 'gas', 'diarrhea', 'constipation',
            # Conditions
            'গ্যাস্ট্রিক', 'আলসার', 'হেপাটাইটিস', 'জন্ডিস',
            'gastric', 'ulcer', 'hepatitis', 'jaundice', 'gastro'
        ],
        
        # চক্ষু বিশেষজ্ঞ (Ophthalmologist)
        'চক্ষু বিশেষজ্ঞ': [
            'চোখ', 'দৃষ্টি', 'চশমা', 'অন্ধত্ব',
            'eye', 'vision', 'sight', 'glasses', 'blind',
            'চক্ষু', 'ছানি', 'গ্লুকোমা',
            'cataract', 'glaucoma', 'ophthalmology', 'optometry'
        ],
        
        # কান নাক গলা বিশেষজ্ঞ (ENT)
        'কান নাক গলা বিশেষজ্ঞ': [
            'কান', 'নাক', 'গলা', 'গলাব্যথা', 'কানব্যথা',
            'ear', 'nose', 'throat', 'sore throat', 'ear pain',
            'ইএনটি', 'সাইনাস', 'টনসিল',
            'ent', 'sinus', 'tonsil', 'hearing', 'deaf'
        ],
        
        # মানসিক রোগ বিশেষজ্ঞ (Psychiatrist)
        'মানসিক রোগ বিশেষজ্ঞ': [
            'মানসিক', 'ডিপ্রেশন', 'উদ্বেগ', 'দুশ্চিন্তা', 'অবসাদ',
            'mental', 'depression', 'anxiety', 'stress', 'panic',
            'মনোরোগ', 'সাইকিয়াট্রি', 'থেরাপি',
            'psychiatry', 'therapy', 'counseling', 'bipolar'
        ],
        
        # কিডনি বিশেষজ্ঞ (Nephrologist)
        'কিডনি বিশেষজ্ঞ': [
            'কিডনি', 'বৃক্ক', 'প্রস্রাব', 'মূত্র',
            'kidney', 'urine', 'urination', 'renal',
            'নেফ্রোলজি', 'ডায়ালিসিস',
            'nephrology', 'dialysis', 'urinary'
        ],
        
        # ডায়াবেটিস বিশেষজ্ঞ (Endocrinologist)
        'এন্ডোক্রাইনোলজিস্ট': [
            'ডায়াবেটিস', 'সুগার', 'থাইরয়েড', 'হরমোন',
            'diabetes', 'sugar', 'thyroid', 'hormone',
            'এন্ডোক্রাইন', 'ইনসুলিন',
            'endocrine', 'insulin', 'metabolism'
        ],
        
        # ক্যান্সার বিশেষজ্ঞ (Oncologist)
        'অনকোলজিস্ট': [
            'ক্যান্সার', 'টিউমার', 'কেমোথেরাপি',
            'cancer', 'tumor', 'chemotherapy', 'oncology',
            'অংকোলজি', 'রেডিওথেরাপি',
            'radiotherapy', 'malignant', 'benign'
        ],
        
        # সার্জন (General Surgeon)
        'সার্জন': [
            'অপারেশন', 'সার্জারি', 'অস্ত্রোপচার',
            'surgery', 'operation', 'surgeon',
            'কাটা', 'সেলাই', 'ক্ষত',
            'wound', 'cut', 'stitch', 'hernia'
        ],
        
        # পালমোনোলজিস্ট (Pulmonologist)
        'পালমোনোলজিস্ট': [
            'ফুসফুস', 'শ্বাস', 'কাশি', 'হাঁপানি',
            'lung', 'breathing', 'cough', 'asthma',
            'পালমোনারি', 'যক্ষ্মা', 'নিউমোনিয়া',
            'pulmonary', 'tuberculosis', 'pneumonia', 'copd'
        ],
        
        # রিউমাটোলজিস্ট (Rheumatologist)
        'রিউমাটোলজিস্ট': [
            'বাত', 'রিউম্যাটিক', 'জয়েন্টে ব্যথা',
            'arthritis', 'rheumatic', 'joint pain',
            'রিউমাটোলজি', 'লুপাস',
            'rheumatology', 'lupus', 'gout'
        ]
    }
    
    # Find best match
    for specialization, keywords in mappings.items():
        for keyword in keywords:
            if keyword in problem:
                return specialization
    
    return None

# Find doctors by specialization
def find_doctors(specialization):
    if not specialization:
        return []
    
    conn = get_db_connection()
    if not conn:
        return []
    
    try:
        cursor = conn.cursor()
        # Try exact match first, then partial match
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

# Check if asking for doctor
def wants_doctor(text):
    doctor_words = ['ডাক্তার', 'doctor', 'চিকিৎসক', 'বিশেষজ্ঞ', 'দেখাবো', 'চাই']
    return any(word in text.lower() for word in doctor_words)

# Get AI advice
def get_advice(problem):
    try:
        response = client.chat.completions.create(
            model="openai/gpt-4o-mini",
            messages=[
                {"role": "system", "content": "তুমি একজন মেডিকেল সহায়ক। সাধারণ পরামর্শ দাও এবং ডাক্তার দেখতে বলো। বাংলায় সহজ করে বলো।"},
                {"role": "user", "content": f"সমস্যা: {problem}"}
            ],
            max_tokens=300,
            temperature=0.7
        )
        return response.choices[0].message.content
    except Exception as e:
        return f"দুঃখিত, এখন পরামর্শ দিতে পারছি না। ডাক্তার দেখান। Error: {e}"

# Main app
def main():
    st.set_page_config(page_title="Medical Assistant", page_icon="🏥")
    st.title("🏥 Medical Assistant")
    st.markdown("**আপনার স্বাস্থ্য সহায়ক** - পরামর্শ ও ডাক্তারের তথ্য")
    
    # Sidebar
    with st.sidebar:
        st.header("🚨 জরুরি সেবা")
        st.write("**জাতীয় জরুরি:** ৯৯৯")
        st.write("**ঢাকা মেডিকেল:** ০২-৮৬২৬৮১২")
        
        if st.button("🗑️ Clear Chat"):
            st.session_state.messages = []
            st.rerun()
    
    # Initialize chat
    if "messages" not in st.session_state:
        st.session_state.messages = []
    
    # Show chat history
    for message in st.session_state.messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])
    
    # User input
    if user_input := st.chat_input("আপনার সমস্যা লিখুন... (যেমন: পা ব্যথা করছে)"):
        # Add user message
        st.session_state.messages.append({"role": "user", "content": user_input})
        with st.chat_message("user"):
            st.markdown(user_input)
        
        # Generate response
        with st.chat_message("assistant"):
            with st.spinner("Processing..."):
                
                if wants_doctor(user_input):
                    # Find doctors
                    specialization = get_specialization(user_input)
                    doctors = find_doctors(specialization) if specialization else []
                    
                    if doctors and specialization:
                        response = f"আপনার জন্য **{specialization}** বিশেষজ্ঞ:\n\n"
                        
                        for doctor in doctors:
                            response += f"### 👨‍⚕️ {doctor[1]}\n"
                            response += f"📍 {doctor[4]} | 📞 {doctor[5]}\n"
                            response += f"💰 ৳{doctor[8]} | ⭐ {doctor[10]}/5\n"
                            response += f"🗓️ {doctor[7]}\n---\n"
                        
                        response += "\n📞 **ফোন করে অ্যাপয়েন্টমেন্ট নিন।**"
                    
                    elif specialization:
                        response = f"""আপনার সমস্যার জন্য **{specialization}** দেখান।
                        
দুঃখিত, এখন এই বিশেষজ্ঞের তথ্য নেই। 
নিকটস্থ হাসপাতালে যোগাযোগ করুন।

**হাসপাতাল:**
- ঢাকা মেডিকেল: ০২-৮৬২৬৮১২
- স্কয়ার: ০২-৮১৫৯৪৫৭"""
                    
                    else:
                        response = """আপনার সমস্যাটি আরো স্পষ্ট করে বলুন।

**উদাহরণ:**
- "পা ব্যথা" → অর্থোপেডিক
- "বুক ব্যথা" → কার্ডিওলজিস্ট  
- "ত্বকের সমস্যা" → ডার্মাটোলজিস্ট"""
                
                else:
                    # Get general advice
                    response = get_advice(user_input)
                    response += "\n\n⚠️ **গুরুত্বপূর্ণ:** সঠিক চিকিৎসার জন্য ডাক্তার দেখান।"
                
                st.markdown(response)
                st.session_state.messages.append({"role": "assistant", "content": response})

if __name__ == "__main__":
    main()
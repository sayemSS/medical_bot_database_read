import streamlit as st
import psycopg2
import openai
import os
from dotenv import load_dotenv
import re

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
        st.error(f"Database connection error: {e}")
        return None

# Debug function - Check available specializations in database
def check_available_specializations():
    conn = get_db_connection()
    if conn:
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT DISTINCT specialization FROM doctors ORDER BY specialization")
            specializations = cursor.fetchall()
            cursor.close()
            conn.close()
            return [spec[0] for spec in specializations]
        except Exception as e:
            st.error(f"Error checking specializations: {e}")
            return []
    return []

# Enhanced keyword mapping with better organization and more comprehensive matches
def get_keyword_mapping():
    return {
        # অর্থোপেডিক সার্জন (Orthopedic)
        'orthopedic_keywords': {
            'specialization_names': ['অর্থোপেডিক', 'অর্থোপেডিক সার্জন', 'Orthopedic', 'Orthopedic Surgeon', 'অর্থো'],
            'symptoms': [
                # শরীরের অংশ
                'পা', 'হাত', 'হাড়', 'হাঁটু', 'কনুই', 'কাঁধ', 'পিঠ', 'ঘাড়', 'পায়ের', 'হাতের',
                'leg', 'hand', 'bone', 'knee', 'elbow', 'shoulder', 'back', 'neck', 'foot', 'arm',
                
                # ব্যথা ও সমস্যা
                'ব্যথা', 'pain', 'ব্যথায়', 'ব্যথার', 'ব্যাথা', 'আঘাত', 'ভাঙা', 'ফেটে', 
                'জয়েন্ট', 'joint', 'হাড়ের', 'bone', 'আর্থ্রাইটিস', 'arthritis',
                'পেশী', 'muscle', 'টেন্ডন', 'tendon', 'লিগামেন্ট', 'ligament',
                'চলাফেরা', 'movement', 'হাঁটতে', 'walking', 'দৌড়াতে', 'running',
                
                # সমস্যার ধরন
                'ফ্র্যাকচার', 'fracture', 'স্প্রেইন', 'sprain', 'ডিসলোকেশন', 'dislocation',
                'স্পন্ডাইলাইটিস', 'spondylitis', 'স্কলিওসিস', 'scoliosis'
            ]
        },
        
        # কার্ডিওলজিস্ট
        'cardiology_keywords': {
            'specialization_names': ['কার্ডিওলজিস্ট', 'Cardiologist', 'হৃদরোগ বিশেষজ্ঞ'],
            'symptoms': [
                'হৃদয়', 'হার্ট', 'heart', 'বুকে ব্যথা', 'chest pain', 'বুক ব্যথা',
                'কার্ডিয়াক', 'cardiac', 'রক্তচাপ', 'blood pressure', 'হাইপার টেনশন',
                'hypertension', 'স্ট্রোক', 'stroke', 'হার্ট অ্যাটাক', 'heart attack'
            ]
        },
        
        # গাইনোকোলজিস্ট
        'gynecology_keywords': {
            'specialization_names': ['গাইনোকোলজিস্ট', 'Gynecologist', 'নারী রোগ বিশেষজ্ঞ'],
            'symptoms': [
                'নারী', 'মহিলা', 'গর্ভাবস্থা', 'pregnancy', 'মাসিক', 'menstruation',
                'গর্ভ', 'womb', 'জরায়ু', 'uterus', 'ডিম্বাশয়', 'ovary',
                'women', 'female', 'lady'
            ]
        },
        
        # ডার্মাটোলজিস্ট
        'dermatology_keywords': {
            'specialization_names': ['ডার্মাটোলজিস্ট', 'Dermatologist', 'চর্মরোগ বিশেষজ্ঞ', 'ত্বকের ডাক্তার'],
            'symptoms': [
                'ত্বক', 'চামড়া', 'skin', 'চুল', 'hair', 'নখ', 'nail',
                'চুলকানি', 'itching', 'ফুসকুড়ি', 'rash', 'দাগ', 'spot', 'ব্রণ', 'acne',
                'একজিমা', 'eczema', 'ছত্রাক', 'fungal', 'অ্যালার্জি', 'allergy'
            ]
        },
        
        # শিশু বিশেষজ্ঞ
        'pediatric_keywords': {
            'specialization_names': ['শিশু বিশেষজ্ঞ', 'Pediatrician', 'শিশুরোগ বিশেষজ্ঞ'],
            'symptoms': [
                'শিশু', 'বাচ্চা', 'child', 'baby', 'infant', 'kid', 'ছোট',
                'নবজাতক', 'newborn', 'pediatric', 'paediatric'
            ]
        },
        
        # নিউরোলজিস্ট
        'neurology_keywords': {
            'specialization_names': ['নিউরোলজিস্ট', 'Neurologist', 'স্নায়ুরোগ বিশেষজ্ঞ'],
            'symptoms': [
                'মাথা', 'head', 'মস্তিষ্ক', 'brain', 'স্মৃতি', 'memory',
                'মাথাব্যথা', 'headache', 'মাথা ব্যথা', 'মাইগ্রেন', 'migraine',
                'স্নায়ু', 'nerve', 'নিউরো', 'neuro', 'খিঁচুনি', 'seizure',
                'প্যারালাইসিস', 'paralysis', 'স্ট্রোক', 'stroke'
            ]
        },
        
        # গ্যাস্ত্রোএন্টেরোলজিস্ট
        'gastro_keywords': {
            'specialization_names': ['গ্যাস্ত্রোএন্টেরোলজিস্ট', 'Gastroenterologist', 'পেটের ডাক্তার'],
            'symptoms': [
                'পেট', 'stomach', 'পেটের', 'বমি', 'vomiting', 'ডায়রিয়া', 'diarrhea',
                'কোষ্ঠকাঠিন্য', 'constipation', 'হজম', 'digestion', 'গ্যাস', 'gas',
                'লিভার', 'liver', 'যকৃত', 'পাকস্থলী', 'gastric'
            ]
        }
    }

# Enhanced doctor finding function
def find_doctors_for_problem(problem):
    problem_lower = problem.lower().strip()
    keyword_mapping = get_keyword_mapping()
    
    # Score each specialization based on keyword matches
    specialization_scores = {}
    
    for category, data in keyword_mapping.items():
        score = 0
        matched_keywords = []
        
        # Check all symptoms and specialization names
        all_keywords = data['symptoms'] + data['specialization_names']
        
        for keyword in all_keywords:
            if keyword.lower() in problem_lower:
                # Weight direct specialization name matches higher
                if keyword in data['specialization_names']:
                    score += 3
                else:
                    score += 1
                matched_keywords.append(keyword)
        
        if score > 0:
            # Get the primary specialization name (first one in the list)
            primary_name = data['specialization_names'][0]
            specialization_scores[primary_name] = {
                'score': score,
                'matched_keywords': matched_keywords
            }
    
    # If we found matching keywords, search for doctors
    if specialization_scores:
        # Sort by score and get the best match
        best_match = max(specialization_scores.items(), key=lambda x: x[1]['score'])
        target_specialization = best_match[0]
        
        # Debug info
        if 'debug_mode' in st.session_state and st.session_state.debug_mode:
            st.write(f"🔍 **Debug Info:**")
            st.write(f"Problem: '{problem}'")
            st.write(f"Best match: {target_specialization} (Score: {best_match[1]['score']})")
            st.write(f"Matched keywords: {', '.join(best_match[1]['matched_keywords'])}")
        
        # Search in database with flexible matching
        doctors = search_doctors_by_specialization(target_specialization)
        return doctors, target_specialization
    
    return [], None

# Enhanced database search with flexible matching
def search_doctors_by_specialization(target_specialization):
    conn = get_db_connection()
    if not conn:
        return []
    
    try:
        cursor = conn.cursor()
        
        # First try exact match
        cursor.execute("""
            SELECT * FROM doctors 
            WHERE LOWER(specialization) = LOWER(%s) 
            ORDER BY rating DESC, consultation_fee ASC
        """, (target_specialization,))
        doctors = cursor.fetchall()
        
        # If no exact match, try partial match
        if not doctors:
            cursor.execute("""
                SELECT * FROM doctors 
                WHERE LOWER(specialization) LIKE LOWER(%s) 
                ORDER BY rating DESC, consultation_fee ASC
            """, (f'%{target_specialization}%',))
            doctors = cursor.fetchall()
        
        # If still no match, try alternative names for orthopedic
        if not doctors and any(ortho_word in target_specialization.lower() for ortho_word in ['অর্থো', 'orthopedic', 'ortho']):
            alternative_names = ['অর্থোপেডিক', 'Orthopedic', 'অর্থোপেডিক সার্জন', 'Orthopedic Surgeon']
            for alt_name in alternative_names:
                cursor.execute("""
                    SELECT * FROM doctors 
                    WHERE LOWER(specialization) LIKE LOWER(%s) 
                    ORDER BY rating DESC, consultation_fee ASC
                """, (f'%{alt_name}%',))
                doctors = cursor.fetchall()
                if doctors:
                    break
        
        cursor.close()
        conn.close()
        return doctors
        
    except Exception as e:
        st.error(f"Error searching doctors: {e}")
        return []

# Improved check if user is asking for doctor
def is_asking_for_doctor(user_input):
    doctor_keywords = [
        'ডাক্তার', 'চিকিৎসক', 'বিশেষজ্ঞ', 'ডক্টর', 'চিকিত্সক',
        'doctor', 'specialist', 'physician', 'consultant',
        'দেখাবো', 'দেখাতে', 'পরামর্শ', 'চিকিৎসা', 'treatment',
        'কোন ডাক্তার', 'which doctor', 'কি ডাক্তার'
    ]
    
    user_lower = user_input.lower()
    return any(keyword in user_lower for keyword in doctor_keywords)

# Debug function for testing keyword matching
def debug_keyword_matching(problem):
    keyword_mapping = get_keyword_mapping()
    problem_lower = problem.lower().strip()
    
    debug_results = []
    
    for category, data in keyword_mapping.items():
        matched_keywords = []
        all_keywords = data['symptoms'] + data['specialization_names']
        
        for keyword in all_keywords:
            if keyword.lower() in problem_lower:
                matched_keywords.append(keyword)
        
        if matched_keywords:
            debug_results.append({
                'category': category,
                'specialization': data['specialization_names'][0],
                'matched_keywords': matched_keywords,
                'score': len(matched_keywords)
            })
    
    return debug_results

# Get all doctors (for display)
def get_all_doctors():
    conn = get_db_connection()
    if conn:
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM doctors ORDER BY rating DESC, consultation_fee ASC")
            doctors = cursor.fetchall()
            cursor.close()
            conn.close()
            return doctors
        except Exception as e:
            st.error(f"Error fetching all doctors: {e}")
            return []
    return []

# Get count of doctors by specialization
def get_doctor_stats():
    conn = get_db_connection()
    if conn:
        try:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT specialization, COUNT(*) as count 
                FROM doctors 
                GROUP BY specialization 
                ORDER BY count DESC
            """)
            stats = cursor.fetchall()
            cursor.close()
            conn.close()
            return stats
        except Exception as e:
            st.error(f"Error fetching doctor stats: {e}")
            return []
    return []

# Get AI medical advice
def get_medical_advice(problem):
    try:
        response = client.chat.completions.create(
            model="openai/gpt-4o-mini",
            messages=[
                {
                    "role": "system", 
                    "content": """আপনি একজন সহায়ক মেডিকেল এসিস্ট্যান্ট। ব্যবহারকারীর সমস্যার জন্য প্রাথমিক পরামর্শ দিন।
                    
                    গুরুত্বপূর্ণ নির্দেশনা:
                    - শুধুমাত্র সাধারণ, নিরাপদ পরামর্শ দিন
                    - সবসময় ডাক্তারের সাথে পরামর্শ করতে বলুন
                    - কোন নির্দিষ্ট ওষুধের নাম বলবেন না
                    - বাংলায় সহজ ভাষায় উত্তর দিন
                    - ঘরোয়া উপায় এবং সাধারণ যত্নের কথা বলুন"""
                },
                {
                    "role": "user", 
                    "content": f"আমার সমস্যা: {problem}"
                }
            ],
            max_tokens=400,
            temperature=0.7
        )
        return response.choices[0].message.content
    except Exception as e:
        return f"দুঃখিত, এই মুহূর্তে পরামর্শ দিতে পারছি না। অনুগ্রহ করে ডাক্তারের সাথে যোগাযোগ করুন। Error: {e}"

# Save chat to database
def save_chat(user_message, bot_response):
    conn = get_db_connection()
    if conn:
        try:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO chat_history (user_message, bot_response) 
                VALUES (%s, %s)
            """, (user_message, bot_response))
            conn.commit()
            cursor.close()
            conn.close()
        except Exception as e:
            st.error(f"Error saving chat: {e}")

# Test database connection
def test_db_connection():
    conn = get_db_connection()
    if conn:
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT version()")
            version = cursor.fetchone()
            cursor.close()
            conn.close()
            return True, version[0] if version else "Unknown"
        except Exception as e:
            return False, str(e)
    return False, "No connection"

# Streamlit App
def main():
    st.set_page_config(
        page_title="Medical Assistant", 
        page_icon="🏥",
        layout="wide"
    )
    
    st.title("🏥 Medical Assistant Chatbot")
    st.markdown("**আপনার বিশ্বস্ত স্বাস্থ্য সহায়ক** - প্রাথমিক পরামর্শ ও বিশেষজ্ঞ ডাক্তারের তথ্য পান")
    
    # Initialize debug mode in session state
    if 'debug_mode' not in st.session_state:
        st.session_state.debug_mode = False
    
    # Sidebar
    with st.sidebar:
        st.header("🚨 জরুরি সেবা")
        st.markdown("""
        **জাতীয় জরুরি সেবা:** ৯৯৯  
        **ঢাকা মেডিকেল:** ০২-৮৬২৬৮১২  
        **বার্ডেম:** ০২-৮৪১৬৬১৮  
        **স্কয়ার:** ০২-৮১৫৯৪৫৭
        """)
        
        st.divider()
        
        st.header("📋 আমাদের সেবাসমূহ")
        st.markdown("""
        ✅ **প্রাথমিক স্বাস্থ্য পরামর্শ**  
        ✅ **বিশেষজ্ঞ ডাক্তার খোঁজা**  
        ✅ **লক্ষণ অনুযায়ী পরামর্শ**  
        ✅ **জরুরি তথ্য সেবা**
        """)
        
        st.divider()
        
        # Quick actions
        if st.button("👨‍⚕️ সব ডাক্তার দেখুন", use_container_width=True):
            st.session_state.show_all_doctors = True
        
        if st.button("📊 ডাক্তার পরিসংখ্যান", use_container_width=True):
            st.session_state.show_stats = True
        
        if st.button("🗑️ চ্যাট রিসেট", use_container_width=True):
            st.session_state.messages = []
            st.rerun()
        
        st.divider()
        
        # Debug section
        st.session_state.debug_mode = st.checkbox("🔍 Debug Mode", value=st.session_state.debug_mode)
        
        if st.session_state.debug_mode:
            st.subheader("Debug Information")
            
            # Test database connection
            is_connected, db_info = test_db_connection()
            if is_connected:
                st.success("Database Connected")
                st.caption(f"DB Info: {db_info}")
            else:
                st.error("Database Connection Failed")
                st.caption(f"Error: {db_info}")
            
            # Available specializations
            specializations = check_available_specializations()
            st.write("**Database এ Available Specializations:**")
            if specializations:
                for spec in specializations:
                    st.write(f"- {spec}")
            else:
                st.error("No specializations found")
            
            # Test keyword matching
            test_input = st.text_input("Test keyword matching:")
            if test_input:
                debug_results = debug_keyword_matching(test_input)
                st.write(f"**Keyword matching results for '{test_input}':**")
                if debug_results:
                    for result in debug_results:
                        st.write(f"- **{result['category']}** ({result['specialization']}) - Score: {result['score']}")
                        st.write(f"  Matched: {', '.join(result['matched_keywords'])}")
                else:
                    st.write("No matches found")
                
                # Test actual doctor search
                doctors, specialization = find_doctors_for_problem(test_input)
                st.write(f"**Doctor search result:**")
                st.write(f"Target specialization: {specialization}")
                st.write(f"Found {len(doctors)} doctors")
    
    # Initialize chat history
    if "messages" not in st.session_state:
        st.session_state.messages = []
    
    # Display chat history
    for message in st.session_state.messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])
    
    # User input
    if prompt := st.chat_input("আপনার স্বাস্থ্য সমস্যা বা প্রশ্ন লিখুন... (যেমন: আমার পা ব্যথা করছে)"):
        # Add user message to chat
        st.session_state.messages.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)
        
        # Generate response
        with st.chat_message("assistant"):
            with st.spinner("চিন্তা করছি..."):
                if is_asking_for_doctor(prompt):
                    # Find and display doctors
                    doctors, target_specialization = find_doctors_for_problem(prompt)
                    
                    if doctors:
                        response = f"আপনার সমস্যার জন্য **{target_specialization}** বিশেষজ্ঞ দেখানো উচিত। এখানে কিছু বিশেষজ্ঞ ডাক্তারের তথ্য:\n\n"
                        
                        for i, doctor in enumerate(doctors[:5]):  # Show maximum 5 doctors
                            response += f"### 👨‍⚕️ **{doctor[1]}**\n"
                            response += f"🏥 **বিশেষত্ব:** {doctor[2]}\n"
                            response += f"📅 **অভিজ্ঞতা:** {doctor[3]} বছর\n"
                            response += f"📍 **এলাকা:** {doctor[4]}\n"
                            response += f"📞 **ফোন:** {doctor[5]}\n"
                            response += f"📧 **ইমেইল:** {doctor[6]}\n"
                            response += f"🗓️ **দিন:** {doctor[7]}\n"
                            response += f"💰 **ফি:** ৳{doctor[8]}\n"
                            response += f"🏢 **চেম্বার:** {doctor[9]}\n"
                            response += f"⭐ **রেটিং:** {doctor[10]}/5.0\n\n"
                            response += "---\n\n"
                        
                        if len(doctors) > 5:
                            response += f"*আরও {len(doctors)-5} জন {target_specialization} বিশেষজ্ঞ আছেন।*\n\n"
                        
                        response += """
**📋 পরবর্তী পদক্ষেপ:**
1. ফোন করে অ্যাপয়েন্টমেন্ট নিন
2. প্রয়োজনীয় কাগজপত্র সাথে নিন
3. লক্ষণগুলো লিখে রাখুন
4. পূর্বের রিপোর্ট থাকলে নিয়ে যান
                        """
                    else:
                        # Even if no doctors found, explain which type of doctor they need
                        if target_specialization:
                            response = f"""
আপনার সমস্যার জন্য **{target_specialization}** বিশেষজ্ঞ দেখানো উচিত।

দুঃখিত, আমাদের ডাটাবেসে এই মুহূর্তে {target_specialization} বিশেষজ্ঞের তথ্য পাওয়া যাচ্ছে না।

**পরামর্শ:**
- নিকটস্থ হাসপাতালে {target_specialization} বিভাগে যোগাযোগ করুন
- সাধারণ চিকিৎসকের কাছ থেকে রেফারেন্স নিন
- জরুরি অবস্থায় ৯৯৯ নম্বরে কল করুন

**বিখ্যাত হাসপাতালসমূহ:**
- ঢাকা মেডিকেল কলেজ হাসপাতাল
- বঙ্গবন্ধু শেখ মুজিব মেডিকেল বিশ্ববিদ্যালয়
- স্কয়ার হাসপাতাল
- ইউনাইটেড হাসপাতাল
                            """
                        else:
                            response = """
আপনার সমস্যাটি আরো স্পষ্টভাবে বর্ণনা করুন যাতে আমি সঠিক বিশেষজ্ঞের পরামর্শ দিতে পারি।

**উদাহরণ:**
- "আমার পা ব্যথা করছে" → অর্থোপেডিক বিশেষজ্ঞ
- "বুকে ব্যথা হচ্ছে" → কার্ডিওলজিস্ট  
- "ত্বকে সমস্যা" → ডার্মাটোলজিস্ট
- "মাথা ব্যথা" → নিউরোলজিস্ট
- "পেটের সমস্যা" → গ্যাস্ত্রোএন্টেরোলজিস্ট

আপনি কোন ধরনের সমস্যায় ভুগছেন তা বলুন।
                            """
                else:
                    # Get medical advice
                    response = get_medical_advice(prompt)
                    response += "\n\n**⚠️ গুরুত্বপূর্ণ:** এটি শুধুমাত্র প্রাথমিক পরামর্শ। সঠিক চিকিৎসার জন্য অবশ্যই ডাক্তারের সাথে পরামর্শ করুন।"
                
                st.markdown(response)
                
                # Add response to chat and save to database
                st.session_state.messages.append({"role": "assistant", "content": response})
                save_chat(prompt, response)
    
    # Show all doctors if requested
    if st.session_state.get("show_all_doctors", False):
        st.divider()
        st.subheader("👨‍⚕️ আমাদের সকল বিশেষজ্ঞ ডাক্তার")
        
        doctors = get_all_doctors()
        if doctors:
            col1, col2 = st.columns(2)
            for i, doctor in enumerate(doctors):
                with col1 if i % 2 == 0 else col2:
                    with st.container():
                        st.markdown(f"### 👨‍⚕️ **{doctor[1]}**")
                        st.markdown(f"**🏥 বিশেষত্ব:** {doctor[2]}")
                        st.markdown(f"**📅 অভিজ্ঞতা:** {doctor[3]} বছর")
                        st.markdown(f"**📍 এলাকা:** {doctor[4]}")
                        st.markdown(f"**📞 ফোন:** {doctor[5]}")
                        st.markdown(f"**💰 ফি:** ৳{doctor[8]}")
                        st.markdown(f"**⭐ রেটিং:** {doctor[10]}/5.0")
                        st.markdown("---")
        else:
            st.error("ডাক্তারদের তথ্য লোড করতে সমস্যা হচ্ছে।")
        
        st.session_state.show_all_doctors = False
    
    # Show doctor statistics if requested
    if st.session_state.get("show_stats", False):
        st.divider()
        st.subheader("📊 ডাক্তার পরিসংখ্যান")
        
        stats = get_doctor_stats()
        if stats:
            col1, col2, col3 = st.columns(3)
            total_doctors = sum([stat[1] for stat in stats])
            
            with col1:
                st.metric("মোট ডাক্তার", total_doctors)
            
            with col2:
                st.metric("বিশেষত্বের সংখ্যা", len(stats))
            
            with col3:
                avg_per_spec = total_doctors / len(stats) if stats else 0
                st.metric("গড় (প্রতি বিশেষত্বে)", f"{avg_per_spec:.1f}")
            
            st.markdown("### বিশেষত্ব অনুযায়ী ডাক্তার সংখ্যা:")
            for spec, count in stats:
                st.markdown(f"- **{spec}:** {count} জন")
        else:
            st.error("পরিসংখ্যান লোড করতে সমস্যা হচ্ছে।")
        
        st.session_state.show_stats = False
    
    # Footer
    st.divider()
    st.markdown("""
    <div style='text-align: center; color: #666; padding: 20px;'>
        <p><strong>Medical Assistant Chatbot</strong> | আপনার বিশ্বস্ত স্বাস্থ্য সহায়ক</p>
        <p><em>এটি শুধুমাত্র প্রাথমিক পরামর্শ। গুরুতর সমস্যায় অবিলম্বে ডাক্তারের সাথে পরামর্শ করুন।</em></p>
        <p><em>🆕 এখন আরও ভাল কীওয়ার্ড ম্যাচিং সিস্টেম - "পা ব্যথা", "হাড়ের সমস্যা" এর জন্য অর্থোপেডিক ডাক্তার খুঁজে পাবেন</em></p>
    </div>
    """, unsafe_allow_html=True)

if __name__ == "__main__":
    main()
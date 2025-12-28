from dotenv import load_dotenv
import streamlit as st
import os
import sqlite3
import google.generativeai as genai

# Load environment variables
load_dotenv()

# Configure GenAI Key
genai.configure(api_key=os.getenv("GOOGLE_API_KEY"))

# Function to Load Google Gemini Model and provide responses
def get_gemini_response(question, prompt):
    try:
        model = genai.GenerativeModel('gemini-pro')
        response = model.generate_content([prompt, question])
        return response.text
    except Exception as e:
        st.error(f"Error with Gemini model: {str(e)}")
        return ""

# Function to clean the AI-generated query
def clean_sql_query(query):
    if not query:
        return ""
    query = query.replace("`", "").replace("sql", "").strip()
    return query

# Function to execute a query on the SQLite database
def execute_sql_query(sql, db):
    try:
        conn = sqlite3.connect(db)
        cur = conn.cursor()
        cur.execute(sql)
        rows = cur.fetchall()
        conn.commit()
        return rows
    except Exception as e:
        st.error(f"SQL query error: {str(e)}")
        return []
    finally:
        conn.close()

# Function to insert data into the database
def insert_student_data(name, student_class, section, marks):
    try:
        conn = sqlite3.connect('student.db')
        cur = conn.cursor()
        cur.execute("INSERT INTO STUDENT (NAME, CLASS, SECTION, MARKS) VALUES (?, ?, ?, ?)", 
                    (name, student_class, section, marks))
        conn.commit()
        st.success(f"Record inserted: {name} in {student_class}, Section {section} with Marks {marks}")
    except Exception as e:
        st.error(f"Error inserting record: {str(e)}")
    finally:
        conn.close()

# Initialize SQLite database
def initialize_database():
    conn = sqlite3.connect('student.db')
    cur = conn.cursor()
    cur.execute('''
        CREATE TABLE IF NOT EXISTS STUDENT (
            NAME TEXT,
            CLASS TEXT,
            SECTION TEXT,
            MARKS INTEGER
        )
    ''')
    conn.commit()
    conn.close()

# Initialize database
initialize_database()

# Streamlit App UI
st.set_page_config(page_title="Gemini SQL App", layout="wide")
st.title("Gemini SQL Query App")

# Tabbed Layout
tabs = st.tabs(["Insert Data", "View Data", "Generate SQL Query"])

# Tab 1: Insert Data
with tabs[0]:
    st.header("Insert Student Record")
    name = st.text_input("Student Name")
    student_class = st.text_input("Class")
    section = st.text_input("Section")
    marks = st.number_input("Marks", min_value=0, max_value=100, step=1)

    if st.button("Add Record", key="insert_record"):
        if name and student_class and section and marks:
            insert_student_data(name, student_class, section, marks)
        else:
            st.error("Please fill in all fields to add a new record.")

# Tab 2: View Data
with tabs[1]:
    st.header("View Student Records")
    if st.button("Show Records", key="show_records"):
        records = execute_sql_query("SELECT * FROM STUDENT", 'student.db')
        if records:
            for row in records:
                st.write(f"Name: {row[0]}, Class: {row[1]}, Section: {row[2]}, Marks: {row[3]}")
        else:
            st.write("No records found.")

# Tab 3: Generate SQL Query
with tabs[2]:
    st.header("Generate SQL Query with Gemini")
    question = st.text_input("Ask a question to generate SQL query")
    if st.button("Generate SQL Query", key="generate_query"):
        prompt = (
            "You are an expert in converting English questions to SQL queries. "
            "The SQL database has a table called STUDENT with columns: NAME, CLASS, SECTION, MARKS. "
            "Generate a valid SQLite SQL query based on the user's question. "
            "Example: 'How many students scored more than 90?' -> 'SELECT COUNT(*) FROM STUDENT WHERE MARKS > 90;'. "
            "Respond only with the SQL query, without extra text."
        )
        generated_sql = get_gemini_response(question, prompt)
        clean_query = clean_sql_query(generated_sql)

        if clean_query:
            st.subheader("Generated SQL Query:")
            st.code(clean_query, language="sql")

            query_result = execute_sql_query(clean_query, 'student.db')
            st.subheader("Query Result:")

            if query_result:
                if len(query_result[0]) == 1:  # Handle scalar result
                    st.write(f"Result: {query_result[0][0]}")
                else:
                    for row in query_result:
                        st.write(row)
            else:
                st.write("No results found.")
        else:
            st.error("Failed to generate a valid SQL query.")

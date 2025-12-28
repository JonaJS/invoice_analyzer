import duckdb
import pandas as pd
import streamlit as st

st.set_page_config(page_title="Invoice Data Finder", layout="wide")
st.title("📂 Invoice Finder")

xltx_file = st.file_uploader(label='', type=["xltx", "xlsx"])

if xltx_file:
    excel_file = pd.read_excel(
                 io= xltx_file,
                 usecols=["number","dueDate","status"])
    excel_file.to_csv('./invoice/invoice.csv', index=False)
    st.success("File succesfully uploaded.")
else:
    st.error('Please upload your xltx file.')

CSV_FILE = './invoice/invoice.csv'

def invoice_formatter(invoices):
    return [inv.strip().replace('FIGI0', 'FIGI').replace('FGGI0', 'FGGI')
        for inv in invoices.split(',')]

@st.cache_data
def get_date_bounds():
    res = duckdb.query(f'''
        SELECT
          MIN(CAST(dueDate AS DATE)),
          MAX(CAST(dueDate AS DATE)),
        FROM '{CSV_FILE}'
        '''
    ).fetchone()

    return res


try:
    min_date_val, max_date_val = get_date_bounds()

    st.sidebar.header("Invoices 📝")

    invoice_input = st.sidebar.text_input(
        label='Enter invoices:',
        placeholder='i.e., FIGI439985,FIGI439907')
    invoice_formatted = invoice_formatter(invoice_input)

    selected_range = st.sidebar.date_input(
        label = "Select Initial and Ending date",
        value = (min_date_val, max_date_val),
        min_value= min_date_val,
        max_value= max_date_val
    )

    if isinstance(selected_range, tuple) and len(selected_range) == 2:
        start_date, end_date = selected_range

        query = f'''
                SELECT
                  number,
                  strftime(CAST(dueDate AS DATE), '%Y-%m-%d') AS dueDate,
                  status
                FROM '{CSV_FILE}'
                WHERE number = ANY({invoice_formatted})
                  AND CAST(dueDate AS DATE) BETWEEN '{start_date}'
                                            AND '{end_date}'
                ORDER BY CAST(dueDate AS DATE) ASC
        '''

        df_results = duckdb.query(query).df()

        st.subheader(f"Showing results from {start_date} to {end_date}")
        st.metric("Total Records Found", len(df_results))

        st.dataframe(df_results, use_container_width=True)

        st.download_button(
            label='Download Results as Excel',
            data = df_results.to_csv(index=False),
            file_name='filtered_invoice.csv',
            mime='text/csv'
        )
    else:
        st.info('Please select both a start and end date in the sidebar.')


except Exception as e:
    st.error(f"Error: {e}")

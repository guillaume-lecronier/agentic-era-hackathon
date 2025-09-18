#!/usr/bin/env python3
"""
GCS Excel Reader Tool: 
  - Read specific Excel files from GCS buckets
  - Returns all rows as JSON data

Auth:
  - ADC: `gcloud auth application-default login`
  - ou GOOGLE_APPLICATION_CREDENTIALS=/chemin/sa.json

Dependencies:
  pip install google-cloud-storage pandas openpyxl

Usage:
  from multi_tool_agent.gcs_tool import read_excel_from_gcs
  
  result = read_excel_from_gcs('my-bucket', 'path/to/file.xlsx')
  if result['success']:
      excel_data = result['data']
      for sheet_name, rows in excel_data.items():
          print(f"Sheet {sheet_name} has {len(rows)} rows")
"""

import io
from typing import Dict, List

import pandas as pd
from google.cloud import storage


def download_bytes(bucket: str, obj: str) -> bytes:
    client = storage.Client()
    blob = client.bucket(bucket).blob(obj)
    return blob.download_as_bytes()


def excel_sheets_and_data(xl_bytes: bytes) -> Dict[str, List[Dict]]:
    """
    Retourne {sheet_name: [row_dict1, row_dict2, ...]} pour toutes les feuilles.
    Chaque row_dict a comme clés les noms de colonnes.
    """
    result: Dict[str, List[Dict]] = {}
    with pd.ExcelFile(io.BytesIO(xl_bytes)) as xf:
        for sheet in xf.sheet_names:
            df = pd.read_excel(xf, sheet_name=sheet, header=0, engine=None)
            
            # Handle MultiIndex columns
            if isinstance(df.columns, pd.MultiIndex):
                df.columns = [" | ".join(map(str, t)) for t in df.columns.tolist()]
            
            # Convert DataFrame to list of dictionaries, handling NaN values
            sheet_data = []
            for _, row in df.iterrows():
                row_dict = {}
                for col, value in row.items():
                    # Convert pandas NaN to None for JSON serialization
                    if pd.isna(value):
                        row_dict[str(col)] = None
                    else:
                        row_dict[str(col)] = value
                sheet_data.append(row_dict)
            
            result[sheet] = sheet_data
    return result


def read_excel_from_gcs(bucket_name: str, object_key: str) -> Dict:
    """
    Lit un fichier Excel depuis GCS et retourne toutes les données sous forme JSON.
    
    Args:
        bucket_name (str): Nom du bucket GCS
        object_key (str): Chemin de l'objet Excel dans le bucket
    
    Returns:
        Dict: Structure JSON contenant:
            - success (bool): True si succès
            - data (dict): {sheet_name: [row_dict1, row_dict2, ...]}
            - error (str): Message d'erreur si échec
            - metadata (dict): Informations sur le fichier
    """
    try:
        # Download the Excel file
        xl_bytes = download_bytes(bucket_name, object_key)
        
        # Read all sheets and their data
        sheets_data = excel_sheets_and_data(xl_bytes)
        
        # Calculate metadata
        total_rows = sum(len(rows) for rows in sheets_data.values())
        sheet_info = {}
        for sheet_name, rows in sheets_data.items():
            sheet_info[sheet_name] = {
                "row_count": len(rows),
                "column_count": len(rows[0].keys()) if rows else 0,
                "columns": list(rows[0].keys()) if rows else []
            }
        
        return {
            "success": True,
            "data": sheets_data,
            "metadata": {
                "bucket": bucket_name,
                "object_key": object_key,
                "path": f"gs://{bucket_name}/{object_key}",
                "total_rows": total_rows,
                "sheet_count": len(sheets_data),
                "sheets": sheet_info
            }
        }
        
    except Exception as e:
        return {
            "success": False,
            "error": str(e),
            "metadata": {
                "bucket": bucket_name,
                "object_key": object_key,
                "path": f"gs://{bucket_name}/{object_key}"
            }
        }

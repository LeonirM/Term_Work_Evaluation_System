import axios from 'axios'

const API = axios.create({
  baseURL: import.meta.env.VITE_API_URL || 'http://localhost:5000/api',
  headers: { 'Content-Type': 'application/json' },
})

API.interceptors.request.use((req) => {
  const token = localStorage.getItem('token');
  if (token) {
    req.headers.Authorization = `Bearer ${token}`;
  }
  return req;
});

export default API

// --- DBATU PDF Extraction ---
export const uploadDBATUPDF = (formData) => 
  API.post('/pdf-upload/', formData, { 
    responseType: 'blob', 
    headers: { 'Content-Type': 'multipart/form-data' } 
  })

export const uploadExcelToPdf = (formData) => 
  API.post('/pdf-upload/excel-to-pdf', formData, { 
    responseType: 'blob', 
    headers: { 'Content-Type': 'multipart/form-data' } 
  })

export const previewData = (formData) =>
  API.post('/pdf-upload/preview', formData, {
    headers: { 'Content-Type': 'multipart/form-data' }
  })

export const generateReport = (data) =>
  API.post('/pdf-upload/generate', data, {
    responseType: 'blob'
  })

export const sendEmailReport = (data) =>
  API.post('/email/send', data)

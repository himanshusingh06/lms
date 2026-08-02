import React from 'react';
import ReactDOM from 'react-dom/client';
import { Provider, useSelector } from 'react-redux';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { CssBaseline, ThemeProvider, createTheme } from '@mui/material';
import { RouterProvider } from 'react-router-dom';
import { store, type RootState } from './app/store';
import { router } from './routes/router';
import './styles.css';

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      staleTime: 60_000,
      refetchOnWindowFocus: false,
      retry: 1,
    },
  },
});

function ShellProviders() {
  const darkMode = useSelector((state: RootState) => state.ui.darkMode);
  const theme = createTheme({
    palette: {
      mode: darkMode ? 'dark' : 'light',
      primary: { main: '#6c63f5' },
      secondary: { main: '#17b897' },
      success: { main: '#17b897' },
      background: darkMode ? { default: '#121522', paper: '#1b2030' } : { default: '#f7f9fc', paper: '#ffffff' },
      error: { main: '#d55353' },
      warning: { main: '#f5a524' },
    },
    shape: { borderRadius: 8 },
    typography: {
      fontFamily: ['Inter', 'Segoe UI', 'Arial', 'sans-serif'].join(','),
      h4: { fontWeight: 700 },
      h5: { fontWeight: 700 },
      h6: { fontWeight: 700 },
    },
    components: {
      MuiButton: { styleOverrides: { root: { textTransform: 'none', fontWeight: 700, borderRadius: 11 } } },
      MuiPaper: {
        styleOverrides: {
          root: { backgroundImage: 'none' },
        },
      },
    },
  });
  return (
    <ThemeProvider theme={theme}>
      <CssBaseline />
      <RouterProvider router={router} />
    </ThemeProvider>
  );
}

ReactDOM.createRoot(document.getElementById('root')!).render(
  <React.StrictMode>
    <Provider store={store}>
      <QueryClientProvider client={queryClient}>
        <ShellProviders />
      </QueryClientProvider>
    </Provider>
  </React.StrictMode>,
);

import React from 'react';
import ReactDOM from 'react-dom/client';
import { Provider } from 'react-redux';
import { legacy_createStore as createStore } from 'redux';
import App from './App';
import './styles.css';

const initialState = {
  interactions: [],
  status: 'idle',
};

function reducer(state = initialState, action) {
  switch (action.type) {
    case 'SET_INTERACTIONS':
      return { ...state, interactions: action.payload };
    case 'SET_STATUS':
      return { ...state, status: action.payload };
    default:
      return state;
  }
}

const store = createStore(reducer);

ReactDOM.createRoot(document.getElementById('root')).render(
  <Provider store={store}>
    <App />
  </Provider>
);

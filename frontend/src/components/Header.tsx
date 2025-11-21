import React from 'react';
import { Bell, Settings } from 'lucide-react';
import { useNavigate } from 'react-router-dom';
import lojaLogo from '../assets/noja.png';

const Header: React.FC = () => {
  const navigate = useNavigate();

  const handleLogout = () => {
    localStorage.removeItem('access_token');
    localStorage.removeItem('user_role');
    localStorage.removeItem('id');
    navigate('/login');
  };

  return (
    <header className="bg-white shadow-sm sticky top-0 z-50 p-4 flex justify-between items-center">
      <div className="flex items-center space-x-4">
        <img src={lojaLogo} alt="Loja Logo" className="h-10" />
        <span className="px-2 py-1 text-xs font-medium bg-green-100 text-green-800 rounded-full">
          Live
        </span>
      </div>
      <div className="flex items-center space-x-4">
        <Bell className="h-6 w-6 text-gray-600 cursor-pointer hover:text-gray-900 transition-colors" />
        <Settings className="h-6 w-6 text-gray-600 cursor-pointer hover:text-gray-900 transition-colors" />
        <button
          onClick={handleLogout}
          className="flex items-center space-x-1 text-gray-600 hover:text-gray-900 transition-colors"
        >
          <svg
            xmlns="http://www.w3.org/2000/svg"
            className="h-6 w-6"
            fill="none"
            viewBox="0 0 24 24"
            stroke="currentColor"
          >
            <path
              strokeLinecap="round"
              strokeLinejoin="round"
              strokeWidth={2}
              d="M17 16l4-4m0 0l-4-4m4 4H7"
            />
          </svg>
          <span className="text-sm">Logout</span>
        </button>
      </div>
    </header>
  );
};

export default Header;

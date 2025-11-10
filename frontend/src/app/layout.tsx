import type { Metadata } from 'next';
import { Inter } from 'next/font/google';
import './globals.css';
import { Navbar } from '@/components/layout/Navbar';
import { Toaster } from '@/components/ui/sonner';

const inter = Inter({ subsets: ['latin'] });

export const metadata: Metadata = {
  title: 'MicroShop - Modern E-Commerce',
  description: 'Next.js 14 + Microservices E-Commerce Platform',
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en">
      <body className={inter.className}>
        <Navbar />
        <main className="min-h-screen bg-gray-50">
          {children}
        </main>
        <Toaster />
        <footer className="border-t bg-white py-8 mt-auto">
          <div className="container mx-auto px-4 text-center text-gray-600">
            <p>&copy; 2025 MicroShop. Built with Next.js 14 + Microservices</p>
          </div>
        </footer>
      </body>
    </html>
  );
}

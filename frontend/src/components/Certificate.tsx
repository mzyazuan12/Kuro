import React from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { X, Award, Download, Share2 } from 'lucide-react';

interface CertificateProps {
  userName: string;
  courseName: string;
  date: string;
  isOpen: boolean;
  onClose: () => void;
}

export function Certificate({ userName, courseName, date, isOpen, onClose }: CertificateProps) {
  return (
    <AnimatePresence>
      {isOpen && (
        <div className="fixed inset-0 z-[100] flex items-center justify-center p-4 bg-black/60 backdrop-blur-sm">
          <motion.div
            initial={{ opacity: 0, scale: 0.9, y: 20 }}
            animate={{ opacity: 1, scale: 1, y: 0 }}
            exit={{ opacity: 0, scale: 0.9, y: 20 }}
            className="relative w-full max-w-4xl bg-[#fdfbf7] rounded-lg shadow-2xl overflow-hidden border-[16px] border-[#c5a059]"
          >
            {/* Certificate Content */}
            <div className="relative p-12 md:p-20 text-center border-4 border-[#c5a059] m-2 flex flex-col items-center">
              {/* Decorative Corner Elements */}
              <div className="absolute top-0 left-0 w-24 h-24 border-t-2 border-l-2 border-[#c5a059] m-4" />
              <div className="absolute top-0 right-0 w-24 h-24 border-t-2 border-r-2 border-[#c5a059] m-4" />
              <div className="absolute bottom-0 left-0 w-24 h-24 border-b-2 border-l-2 border-[#c5a059] m-4" />
              <div className="absolute bottom-0 right-0 w-24 h-24 border-b-2 border-r-2 border-[#c5a059] m-4" />

              <Award className="w-16 h-16 text-[#c5a059] mb-8" />
              
              <h1 className="text-4xl md:text-5xl font-serif text-[#3e2723] mb-4 tracking-widest uppercase">
                Certificate of Achievement
              </h1>
              
              <div className="w-48 h-0.5 bg-[#c5a059] mb-12" />
              
              <p className="text-xl md:text-2xl text-[#5d4037] italic mb-6 font-serif">
                This is to certify that
              </p>
              
              <h2 className="text-5xl md:text-7xl text-[#2d1e1a] mb-8 font-['Pinyon_Script'] py-4">
                {userName}
              </h2>
              
              <p className="text-lg md:text-xl text-[#5d4037] italic mb-6 font-serif">
                has successfully completed the course
              </p>
              
              <h3 className="text-3xl md:text-4xl text-[#3e2723] mb-12 font-['Great_Vibes']">
                {courseName}
              </h3>
              
              <div className="flex justify-between w-full max-w-2xl mt-8">
                <div className="flex flex-col items-center">
                  <div className="w-48 h-px bg-[#c5a059] mb-2" />
                  <p className="text-[#5d4037] font-serif text-sm">Date</p>
                  <p className="text-[#2d1e1a] font-['Great_Vibes'] text-xl">{date}</p>
                </div>
                <div className="flex flex-col items-center">
                  <div className="w-48 h-px bg-[#c5a059] mb-2" />
                  <p className="text-[#5d4037] font-serif text-sm">Signature</p>
                  <p className="text-[#2d1e1a] font-['Pinyon_Script'] text-2xl">Orchids AI</p>
                </div>
              </div>
            </div>

            {/* Actions */}
            <div className="absolute top-4 right-4 flex gap-2">
               <button 
                onClick={onClose}
                className="p-2 bg-black/10 hover:bg-black/20 rounded-full transition-colors text-[#3e2723]"
              >
                <X className="w-6 h-6" />
              </button>
            </div>
            
            <div className="bg-white/80 backdrop-blur-md p-4 flex justify-center gap-4 border-t border-[#c5a059]/20">
              <button className="flex items-center gap-2 px-6 py-2 bg-[#3e2723] text-white rounded-lg hover:bg-[#2d1e1a] transition-colors">
                <Download className="w-4 h-4" />
                Download PDF
              </button>
              <button className="flex items-center gap-2 px-6 py-2 border border-[#3e2723] text-[#3e2723] rounded-lg hover:bg-[#3e2723]/5 transition-colors">
                <Share2 className="w-4 h-4" />
                Share
              </button>
            </div>
          </motion.div>
        </div>
      )}
    </AnimatePresence>
  );
}

"use client"
import React from "react";

interface UserProps {
  img: string;
  name: string;
  width?: number;
}

const User: React.FC<UserProps> = ({ img, name, width = 200 }) => {
  return (
    <section>
      {/* eslint-disable-next-line @next/next/no-img-element -- image de démonstration passée en prop (non optimisable) */}
      <img src={img} alt={name} width={width} />
    </section>
  );
};

export default User;
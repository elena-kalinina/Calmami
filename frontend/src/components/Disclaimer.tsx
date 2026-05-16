interface Props {
  text: string;
}

export function Disclaimer({ text }: Props) {
  return (
    <p
      style={{
        fontSize: 11.5,
        color: "var(--muted)",
        textAlign: "center",
        marginTop: 18,
        opacity: 0.6,
        lineHeight: 1.6,
        fontStyle: "italic",
        maxWidth: 460,
        marginLeft: "auto",
        marginRight: "auto",
      }}
    >
      {text}
    </p>
  );
}

#pragma once
#include "cena.hpp"
#include "Location.hpp"
#include <functional>
#include <nlohmann/json.hpp>
#include <optional>

struct ResultadoPrevia {
    std::vector<modelo::Face> faces;
    std::vector<int> vinculos;
    std::vector<modelo::Segmento> linhas;
    std::wstring nome;
    std::array<double,6> referencia{};
    std::vector<std::array<double,6>> caixas;
};

struct DestinosObjeto {
    bool bibliotecaInterna = true;
    std::optional<IO::Location> pastaExterna;
};

using GravarObjeto=std::function<void(ResultadoPrevia&,const nlohmann::json&,const DestinosObjeto&)>;
bool abrirPrevia(const std::vector<Parte>& partes, const nlohmann::json& materiais, const GravarObjeto& gravar);

std::wstring nomeDisponivel(const std::wstring& nome);

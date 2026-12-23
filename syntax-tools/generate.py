#!/usr/bin/env python3
"""Generate syntaxes/pss.tmLanguage.json (PSS 3.1, Accellera LRM Clause 4 + Annex B/C/D).

The emitted JSON is what the extension ships; edit this file and regenerate rather than editing the JSON by hand.
Regexes are composed from shared pieces (identifiers, type ids, keyword sets) so they stay consistent.
"""
import json, os, sys

OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'syntaxes', 'pss.tmLanguage.json'))

# ---- Table 3 (4.4) reserved keywords -------------------------------------------------------------
KEYWORDS = """abstract action activity annotation array as assert atomic bind bins bit body bool break buffer
chandle class compile component concat const constraint continue cover covergroup coverpoint cross
declaration default disable dist do dynamic else enum eventually exec export extend false file float32
float64 forall foreach function has header if iff ignore_bins illegal_bins import in init_down init_up
inout input instance int join_branch join_first join_none join_select list lock map match monitor mutable
null numeric output overlap override package parallel pool post_solve pre_body pre_solve private protected
public pure rand randomize ref repeat replicate resource return run_end run_start schedule select sequence
set share soft solve state static stream string struct super symbol target this true type typedef unique
void while with yield""".split()
assert len(KEYWORDS) == 118, len(KEYWORDS)


def alt(words):
    """Alternation, longest first so shorter words never shadow longer ones."""
    return '|'.join(sorted(set(words), key=lambda w: (-len(w), w)))


ID = r'[A-Za-z_][A-Za-z0-9_]*'
ESC = r'\\[!-~]+'                       # 4.3 escaped identifier (ends at whitespace)
NAME = rf'(?:{ID}|{ESC})'
# A name on its own, tried only where a word starts: inside a long word each letter would read the rest again.
WORD_START = r'(?<![A-Za-z0-9_])'
WHOLE_NAME = rf'(?:{WORD_START}{ID}|{ESC})'
NOT_KW = rf'(?!(?:{alt(KEYWORDS)})\b)'
QID = rf'{WORD_START}(?<!::)(?:::\s*)?{NOT_KW}{ID}(?:\s*::\s*{ID})*'   # B.19 type_identifier (without template values)
TARGS = r'\s*<[^;{}()]{0,1000}>'                     # template_param_value_list (single line, greedy; bounded, or a row of `<` is slow)
DIMS = r'\s*\[[^\[\]]*\]'
DOMAIN = r'\s*\b(in)\s*(\[[^\[\]]*\])'

EXEC_KINDS = alt('pre_solve post_solve pre_body body header declaration run_start run_end init_down init_up'.split())
PRIMITIVES = alt('int bit bool string chandle float32 float64'.split())
COLLECTIONS = alt('array list map set'.split())
OBJECT_KINDS = 'buffer stream state resource'.split()
TYPE_DECL_KW = alt('action component struct monitor annotation covergroup symbol'.split() + OBJECT_KINDS)
CATEGORY_KW = alt('type struct numeric action monitor component'.split() + OBJECT_KINDS)

CONTROL = alt('''eventually replicate continue parallel schedule sequence default foreach forall overlap
atomic concat repeat return select break match while yield else iff do if'''.split())
MODIFIERS = alt('''protected abstract instance override dynamic mutable private extend output public static
target const inout input share solve lock pure rand soft ref'''.split())
STORAGE_TYPES = alt('''annotation constraint covergroup coverpoint component activity function resource
monitor package typedef action buffer stream struct symbol class cross state enum exec pool'''.split())
OTHER_KW = alt('randomize disable assert export import unique cover bind dist file with has as'.split())

# ---- Annex C (core library) ------------------------------------------------------------------------
PACKAGES = alt('addr_reg_pkg executor_pkg sync_pkg std_pkg'.split())
LIB_TYPES = alt('''transparent_addr_region_s transparent_addr_claim_s transparent_addr_space_c contiguous_addr_space_c
target_execution_unit_c empty_executor_trait_s alloc_access_mode_e message_verbosity_e sized_addr_handle_s
addr_region_base_s addr_space_group_c alloc_share_mode_e empty_addr_trait_s addr_claim_base_s addr_space_base_c
alloc_base_mode_s alloc_skip_mode_e mem_access_desc_s target_language_e executor_claim_s executor_group_c
executor_trait_s executor_base_c addr_handle_t addr_region_s file_handle_t file_option_e addr_claim_s
addr_trait_s endianness_e float_base_s reg_group_c reg_sized_c executor_c reg_access reg_base_c channel_c
float32_s float64_s packed_s sizeof_s node_s reg_c'''.split())
LIB_CONSTS = alt('''nullfilehandle LITTLE_ENDIAN SAME_ADDRESS BIG_ENDIAN nullhandle DONT_SKIP EXCLUSIVE READWRITE
WRITEONLY READONLY TRUNCATE OVERLAP APPEND MEDIUM RANDOM SHARED FULL HIGH NONE READ SKIP LOW'''.split())
LIB_FUNCS = alt('''get_mnemonic_of_instance_array get_offset_of_instance_array add_nonallocatable_region
get_target_execution_unit set_target_execution_unit get_mnemonic_of_instance make_handle_from_handle
get_offset_of_instance make_handle_from_claim use_symbolic_reg_names get_mnemonic_of_path get_target_language
set_target_language get_offset_of_path addr_value_solve file_write_lines write_val_masked file_read_lines
add_addr_space addr_value_abs float_exponent float_mantissa urandom_range add_executor get_filename set_executor
set_filename set_mnemonic write_fields write_masked write_struct file_exists get_context read_struct write_bytes
write_field add_region addr_value file_close file_write float_sign get_handle read_bytes set_handle file_open
file_read write_val executor read_val to_float get_tag message try_get try_put urandom write16 write32 write64
format read16 read32 read64 write8 acosh asinh atan2 atanh error fatal floor hypot log10 print read8 round write
acos asin atan ceil cosh read sinh sqrt tanh cos exp get log pow put sin tan'''.split())
METHODS = alt('''str_from_chars push_front find_last pop_front push_back find_all pop_back shuffle to_list delete
insert to_set values chars clear lower split upper find join keys size sum'''.split())
OPTIONS = alt('detect_overlap auto_bin_max per_instance at_least comment weight goal name'.split())


def r(name, **kw):
    d = {}
    if name:
        d['name'] = name
    d.update(kw)
    return d


def inc(*names):
    return [{'include': n if n.startswith(('source.', '$')) else '#' + n} for n in names]


def caps(*scopes):
    """captures dict from positional scopes; dicts are passed through (e.g. {'patterns': ...})."""
    out = {}
    for i, s in enumerate(scopes, 1):
        if s is None:
            continue
        out[str(i)] = s if isinstance(s, dict) else {'name': s}
    return out


def whole(scope):
    return {'0': {'name': scope}}


# Variable, parameter, field, enum-member and constant names get no scope of their own: TextMate cannot follow
# a name to its declaration, so it cannot tell what a name is. They are left to the language server's semantic
# tokens. Declarator names are still captured (so other rules do not re-match them); only escaped identifiers
# keep a scope there.
NAME_CAP = {'patterns': [{'include': '#escaped-identifier'}]}


def pats(*names):
    return {'patterns': inc(*names)}


repo = {}

# ---- Comments (4.1) ---------------------------------------------------------------------------------
# ---- Documentation comments (Doxygen) -------------------------------------------------------------------
# Block docs  /** ... */  /*! ... */  /*****...banner...****/  (and member docs /**< ... */)  and line docs  /// ...  //! ...  (///<).
# Inside them: Doxygen commands (\cmd or @cmd), @param/@tparam names and directions, an automatic brief
# (first sentence, as with JAVADOC_AUTOBRIEF) or an explicit @brief paragraph, Markdown (emphasis, code,
# headings, lists, quotes, links, fenced code), Doxygen HTML tags, and value hints: @default, @range, @min and
# @max, inside a @param/\param paragraph (after it, in any order, until a blank line or the next section command)
# for that parameter, or in the brief and description for the declaration itself (there a @range needs two
# bounds or brackets, as the language server reads it). Fenced code and @code blocks are highlighted as PSS (or C/C++/SV by language).
DOC_LEAD = r'(?<![^\s*!/(\[])'                    # a command follows whitespace, '*', '!', '/', '(' or '['
DOC_DECOR = r'(?:\s*\*+(?=\s)|\s*//[/!]<?)'        # ' * ' decoration of a block line, '///' of a line doc
DOC_SECTION = alt('''brief short param tparam return returns result retval throw throws exception arg li
note warning attention remark remarks pre post invariant deprecated todo bug test since version author authors
date copyright details see sa par paragraph xrefitem class struct union enum fn var def typedef file namespace
package interface protocol property category defgroup addtogroup ingroup weakgroup mainpage page section
subsection subsubsection name overload internal endinternal cond endcond if ifnot else elseif endif parblock
endparblock code endcode verbatim endverbatim dot enddot msc endmsc startuml enduml htmlonly endhtmlonly
latexonly endlatexonly xmlonly endxmlonly rtfonly endrtfonly manonly endmanonly docbookonly enddocbookonly
copydoc copybrief copydetails private privatesection protected protectedsection public publicsection pure
static hideinitializer showinitializer callgraph callergraph hidecallgraph hidecallergraph showrefby hiderefby
showrefs hiderefs nosubgrouping tableofcontents mainpage headerfile memberof relates related relatesalso
relatedalso extends implements ingroup example include includelineno includedoc dontinclude snippet
snippetdoc snippetlineno line skip skipline until image dotfile mscfile diafile anchor'''.split())
DOC_INLINE_CMDS = alt('''a b c e em p n ref refitem link endlink cite emoji anchor sub sup'''.split())
DOC_HTML = alt('''a b blockquote br caption center cite code dd del dfn div dl dt em h1 h2 h3 h4 h5 h6 hr i
img ins kbd li ol p pre s small span strike strong sub sup table td th tr tt u ul var details summary'''.split())
DOC_VALUE = r'''(?:"[^"]*"|\{[^}]*\}|[-+]?[\w.']+(?:::[\w.']+)*)'''
DOC_RANGE = rf'(?:[\[(][^\])]*[\])]|{DOC_VALUE}(?:\s*(?:\.\.|:|,|-|\bto\b)\s*{DOC_VALUE})?)'
PARAM_CMD = r'param|tparam|arg'
SECTION_PARAS = alt('''return returns result retval throw throws exception deprecated note warning attention important
remark remarks pre post invariant since version author authors date copyright todo bug test par'''.split())

repo['doc-value'] = {'patterns': inc('numbers', 'string-double') + [
    r('constant.language.boolean.pss', match=r'\b(?:true|false)\b'),
    r('keyword.operator.range.pss', match=r'\.\.|\bto\b'),
    r('keyword.operator.range.pss', match=r"(?<=[\w')\]])\s*-\s*(?=[-+]?[\w'(\[])"),   # 1-20
    r('keyword.operator.arithmetic.pss', match=r'[-+](?=\s*[\d.])'),
    r('punctuation.section.brackets.pss', match=r'[\[\]()]'),
    r('punctuation.section.braces.pss', match=r'[{}]'),
    r('punctuation.separator.pss', match=r'[,:]'),
    r('variable.other.constant.pss', match=rf'{ID}(?:\s*::\s*{ID})*'),
]}
repo['doc-value-hints'] = {'patterns': [
    # only included in a @param paragraph: @default 32   @range 1-20   @range [8..64]   @min 8   @max 64
    r('meta.doc.default.pss', match=rf'{DOC_LEAD}([@\\]default)\s+({DOC_VALUE})',
      captures=caps('storage.type.class.doxygen.pss', pats('doc-value'))),
    r('meta.doc.range.pss', match=rf'{DOC_LEAD}([@\\]range)\s+({DOC_RANGE})',
      captures=caps('storage.type.class.doxygen.pss', pats('doc-value'))),
    r('meta.doc.range.pss', match=rf'{DOC_LEAD}([@\\](?:min|max))\s+({DOC_VALUE})',
      captures=caps('storage.type.class.doxygen.pss', pats('doc-value'))),
]}

# outside a @param paragraph: the declaration's own hints (a field, a constant); a range needs two bounds or brackets
DOC_RANGE_OWN = rf'(?:[\[(][^\])]*[\])]|{DOC_VALUE}\s*(?:\.\.|:|,|-|\bto\b)\s*{DOC_VALUE})'
repo['doc-value-hints-own'] = {'patterns': [
    r('meta.doc.default.pss', match=rf'{DOC_LEAD}([@\\]default)\s+({DOC_VALUE})',
      captures=caps('storage.type.class.doxygen.pss', pats('doc-value'))),
    r('meta.doc.range.pss', match=rf'{DOC_LEAD}([@\\]range)\s+({DOC_RANGE_OWN})',
      captures=caps('storage.type.class.doxygen.pss', pats('doc-value'))),
    r('meta.doc.range.pss', match=rf'{DOC_LEAD}([@\\](?:min|max))\s+({DOC_VALUE})',
      captures=caps('storage.type.class.doxygen.pss', pats('doc-value'))),
]}

NOT_END = r'(?:(?!\*/).)'   # inline spans never run past the end of a block comment
repo['doc-markdown'] = {'patterns': [
    r('markup.inline.raw.string.pss', match=r'(?<!`)(`+)(?!`)(.+?)(?<!`)(\1)(?!`)',
      captures=caps('punctuation.definition.raw.pss', None, 'punctuation.definition.raw.pss')),
    r('markup.bold.markdown.pss markup.italic.markdown.pss',
      match=rf'(?<![\w*])(\*\*\*|___)(?=[^\s*_])({NOT_END}+?)(?<=[^\s*_])\1(?![\w*/])',
      captures=caps('punctuation.definition.bold.pss', pats('doc-inline'), 'punctuation.definition.bold.pss')),
    r('markup.bold.markdown.pss',
      match=rf'(?<![\w*])(\*\*|__)(?=[^\s*_])({NOT_END}+?)(?<=[^\s*_])\1(?![\w*/])',
      captures=caps('punctuation.definition.bold.pss', pats('doc-inline'), 'punctuation.definition.bold.pss')),
    r('markup.italic.markdown.pss',
      match=rf'(?<![\w*])(\*)(?=[^\s*])((?:(?!\*/)[^*])+?)(?<=[^\s*])(\*)(?![\w*/])',
      captures=caps('punctuation.definition.italic.pss', pats('doc-inline'), 'punctuation.definition.italic.pss')),
    r('markup.italic.markdown.pss',
      match=rf'(?<![\w_])(_)(?=[^\s_])({NOT_END}+?)(?<=[^\s_])(_)(?![\w_])',
      captures=caps('punctuation.definition.italic.pss', pats('doc-inline'), 'punctuation.definition.italic.pss')),
    r('markup.strikethrough.markdown.pss', match=rf'(~~)(?=\S)({NOT_END}+?)(?<=\S)(~~)',
      captures=caps('punctuation.definition.strikethrough.pss', None, 'punctuation.definition.strikethrough.pss')),
    # [text](url "title"), ![alt](path), [text][ref], <https://...>, bare URLs
    r('meta.link.inline.markdown.pss', match=r'(!?\[)([^\]]*)(\])(\()([^)\s]*)(?:\s+("[^"]*"))?(\))',
      captures=caps('punctuation.definition.link.title.begin.pss', 'string.other.link.title.markdown.pss',
                    'punctuation.definition.link.title.end.pss', 'punctuation.definition.metadata.pss',
                    'markup.underline.link.markdown.pss', 'string.other.link.description.title.pss',
                    'punctuation.definition.metadata.pss')),
    r('meta.link.reference.markdown.pss', match=r'(\[)([^\]]+)(\])(\[)([^\]]*)(\])',
      captures=caps('punctuation.definition.link.title.begin.pss', 'string.other.link.title.markdown.pss',
                    'punctuation.definition.link.title.end.pss', 'punctuation.definition.constant.begin.pss',
                    'constant.other.reference.link.markdown.pss', 'punctuation.definition.constant.end.pss')),
    r('meta.link.inet.markdown.pss', match=r'(<)((?:https?|ftp|file)://[^>\s]+|mailto:[^>\s]+)(>)',
      captures=caps('punctuation.definition.link.pss', 'markup.underline.link.markdown.pss',
                    'punctuation.definition.link.pss')),
    r('markup.underline.link.markdown.pss', match=r'''\b(?:https?|ftp)://[^\s<>()\[\]"'`]*[^\s<>()\[\]"'`.,;:*]'''),
    # Doxygen HTML subset
    r('meta.tag.inline.html.pss', match=rf'(</?)({DOC_HTML})\b((?:[^<>*]|\*(?!/))*?)(/?>)',
      captures=caps('punctuation.definition.tag.begin.pss', 'entity.name.tag.html.pss',
                    {'patterns': [r('entity.other.attribute-name.html.pss', match=r'[\w-]+(?==)'),
                                  r('string.quoted.double.html.pss', match=r'"[^"]*"')]},
                    'punctuation.definition.tag.end.pss')),
]}
repo['doc-inline'] = {'patterns': inc('doc-markdown') + [
    r('constant.character.escape.pss', match=r'\\(?:[\\@&$#<>%".|=]|::|---?)'),
    r('markup.inline.raw.math.pss', match=r'([@\\]f\$)(.*?)([@\\]f\$)',
      captures=caps('storage.type.class.doxygen.pss', None, 'storage.type.class.doxygen.pss')),
    r(None, match=rf'{DOC_LEAD}([@\\]b)\s+(\S+)', captures=caps('storage.type.class.doxygen.pss', 'markup.bold.pss')),
    r(None, match=rf'{DOC_LEAD}([@\\](?:em|e|a))\s+(\S+)',
      captures=caps('storage.type.class.doxygen.pss', 'markup.italic.pss')),
    r(None, match=rf'{DOC_LEAD}([@\\][cp])\s+(\S+)',
      captures=caps('storage.type.class.doxygen.pss', 'markup.inline.raw.string.pss')),
    r(None, match=rf'{DOC_LEAD}([@\\](?:ref|see|sa|link|copydoc|copybrief|copydetails|relates|memberof|extends|implements))'
                  rf'\s+((?:::)?{ID}(?:(?:::|\.|#){ID})*(?:\(\))?)',
      captures=caps('storage.type.class.doxygen.pss', 'markup.underline.link.pss')),
    r('storage.type.class.doxygen.pss', match=rf'{DOC_LEAD}[@\\](?:{DOC_SECTION}|{DOC_INLINE_CMDS})\b(?:\{{[^}}]*\}})?'),
]}


def doc_body(kind):
    """Rules of a doc comment body. kind 'block' (/** */) or 'line' (/// lines); they differ in how they end."""
    close = r'(?=\*/)' if kind == 'block' else r'(?=^(?!\s*//[/!]))'
    blank = rf'(?=^{DOC_DECOR}?\s*$)'
    section = rf'(?={DOC_LEAD}[@\\](?:{DOC_SECTION})\b)'
    block_start = rf'(?=^{DOC_DECOR}?\s*(?:`{{3,}}|~{{3,}}|#{{1,6}}\s|[-+]\s|-#\s|\d+[.)]\s|>\s))'
    para_end = f'{close}|{blank}|{section}|{block_start}'   # a paragraph also ends where a Markdown block starts
    fence_guard = rf'^(?!{DOC_DECOR}?\s*(?:`{{3,}}|~{{3,}}))(?!.*\*/)' if kind == 'block' else \
        rf'^(?={DOC_DECOR})(?!{DOC_DECOR}?\s*(?:`{{3,}}|~{{3,}}))'
    cmd_guard = rf'^(?!.*[@\\]endcode\b)(?!.*\*/)' if kind == 'block' else rf'^(?={DOC_DECOR})(?!.*[@\\]endcode\b)'

    def embedded(lang_scope, grammar, guard):
        body = inc('doc-decoration') + [{'include': grammar}]
        # begin repeats the while condition's lookaheads: otherwise, once the while fails on the closing line,
        # the \G begin would match again at the start of that same line and re-enter the code
        return r(None, begin='\\G' + guard[1:], **{'while': guard}, contentName=f'meta.embedded.block.doc.{lang_scope}.pss',
                 patterns=body)

    langs = [(r'pss|', 'pss', '$self'), (r'c|h|dpi_c|DPI_C|C', 'c', 'source.c'),
             (r'cpp|c\+\+|cc|hpp|CPP', 'cpp', 'source.cpp'),
             (r'sv|systemverilog|verilog|SV', 'sv', 'source.systemverilog')]
    rules = []
    for lang_re, key, grammar in langs:
        rules.append(r('markup.fenced_code.block.doc.pss',
                       begin=rf'(?:^({DOC_DECOR})?|\G)\s*(`{{3,}}|~{{3,}})\s*(\{{?\.?(?:{lang_re})\}}?)\s*$',
                       beginCaptures=caps('punctuation.definition.comment.documentation.pss',
                                          'punctuation.definition.markdown.pss', 'fenced_code.block.language.pss'),
                       end=rf'^({DOC_DECOR})?\s*(\2)|{close}',
                       endCaptures=caps('punctuation.definition.comment.documentation.pss',
                                        'punctuation.definition.markdown.pss'),
                       patterns=[embedded(key, grammar, fence_guard)]))
        rules.append(r('meta.code.doxygen.pss',
                       begin=rf'{DOC_LEAD}([@\\]code)(\{{\.(?:{lang_re})\}})' + ('?' if key == 'pss' else '') + r'(?=\s|$)',
                       beginCaptures=caps('storage.type.class.doxygen.pss', 'fenced_code.block.language.pss'),
                       end=rf'{DOC_LEAD}([@\\]endcode)\b|{close}',
                       endCaptures=caps('storage.type.class.doxygen.pss'),
                       patterns=inc('doc-decoration') + [embedded(key, grammar, cmd_guard)]))
    rules += [
        # any other fence language, @verbatim, @dot, @msc, @startuml, @f[ ... @f], @xxxonly: raw text
        r('markup.fenced_code.block.doc.pss', begin=rf'(?:^({DOC_DECOR})?|\G)\s*(`{{3,}}|~{{3,}})\s*(\S*)\s*$',
          beginCaptures=caps('punctuation.definition.comment.documentation.pss', 'punctuation.definition.markdown.pss',
                             'fenced_code.block.language.pss'),
          end=rf'^({DOC_DECOR})?\s*(\2)|{close}',
          endCaptures=caps('punctuation.definition.comment.documentation.pss', 'punctuation.definition.markdown.pss'),
          patterns=inc('doc-decoration') + [r('markup.raw.block.pss', match=r'.+')]),
        r('markup.raw.block.doxygen.pss',
          begin=rf'{DOC_LEAD}([@\\](verbatim|dot|msc|startuml|htmlonly|latexonly|xmlonly|rtfonly|manonly|docbookonly))\b',
          beginCaptures=caps('storage.type.class.doxygen.pss'),
          end=rf'{DOC_LEAD}([@\\]end(?:\2|uml))\b|{close}', endCaptures=caps('storage.type.class.doxygen.pss'),
          patterns=inc('doc-decoration')),
        r('markup.raw.block.math.pss', begin=rf'([@\\]f[\[{{])', beginCaptures=caps('storage.type.class.doxygen.pss'),
          end=rf'([@\\]f[\]}}])|{close}', endCaptures=caps('storage.type.class.doxygen.pss'),
          patterns=inc('doc-decoration')),
        # explicit brief paragraph
        r(None, begin=rf'{DOC_LEAD}([@\\](?:brief|short))\b', beginCaptures=caps('storage.type.class.doxygen.pss'),
          end=para_end, contentName='meta.paragraph.brief.pss strong.brief.pss',
          patterns=inc('doc-decoration', 'doc-value-hints-own', 'doc-inline')),
        # @param[in,out] a, b  description   /   @tparam T description
        r('meta.paragraph.param.doxygen.pss',
          begin=rf'{DOC_LEAD}([@\\](?:{PARAM_CMD}))(?:\s*(\[)\s*((?:in|out)(?:\s*,?\s*(?:in|out))?)\s*(\]))?'
                rf'\s+((?:{ID}|\.\.\.)(?:\s*,\s*(?:{ID}|\.\.\.))*)',
          beginCaptures=caps('storage.type.class.doxygen.pss', 'punctuation.definition.parameters.begin.pss',
                             {'patterns': [r('keyword.other.parameter.direction.$0.pss', match=r'in|out')]},
                             'punctuation.definition.parameters.end.pss',
                             {'patterns': [r('variable.parameter.pss', match=rf'{ID}|\.\.\.'),
                                           r('punctuation.separator.comma.pss', match=',')]}),
          end=para_end, patterns=inc('doc-decoration', 'doc-value-hints', 'doc-inline')),
        # other section paragraphs (@return, @note, ...): no value hints inside, as the language server reads them
        r(None, begin=rf'{DOC_LEAD}([@\\](?:{SECTION_PARAS}))\b', beginCaptures=caps('storage.type.class.doxygen.pss'),
          end=para_end, patterns=inc('doc-decoration', 'doc-inline')),
        # line-start Markdown: headings, list bullets, block quotes, rules
        r(None, match=rf'^({DOC_DECOR})?\s*(#{{1,6}})\s+({NOT_END}*?)(?:\s+#+)?\s*(?=\*/|$)',
          captures=caps('punctuation.definition.comment.documentation.pss',
                        'markup.heading.markdown.pss punctuation.definition.heading.pss',
                        {'name': 'markup.heading.markdown.pss', 'patterns': inc('doc-inline')})),
        # bullets: '-', '+', '-#', '1.'; a '*' bullet only after the ' * ' decoration (Doxygen strips that one)
        r(None, match=rf'^(?:({DOC_DECOR})?\s*([-+]|-#|\d+[.)])|(\s*\*+)\s+(\*))(?=\s)(?:\s+(\[[ xX]\]))?',
          captures=caps('punctuation.definition.comment.documentation.pss',
                        'punctuation.definition.list.begin.markdown.pss',
                        'punctuation.definition.comment.documentation.pss',
                        'punctuation.definition.list.begin.markdown.pss', 'constant.language.checkbox.pss')),
        r(None, match=rf'^({DOC_DECOR})?\s*(>)(?=\s)',
          captures=caps('punctuation.definition.comment.documentation.pss',
                        'punctuation.definition.quote.begin.markdown.pss')),
        r(None, match=rf'^({DOC_DECOR})?\s*((?:-\s*){{3,}}|(?:_\s*){{3,}})$',
          captures=caps('punctuation.definition.comment.documentation.pss', 'meta.separator.markdown.pss')),
    ] + inc('doc-value-hints-own', 'doc-decoration', 'doc-inline')
    brief = r(None, begin=rf'\G(?!\s*(?:\*+\s+)?[@\\](?:{DOC_SECTION})\b)(?!\s*(?:`{{3,}}|~{{3,}}))',
              end=rf'(?<=[.!?])(?=\s)|{para_end}', contentName='meta.paragraph.brief.pss strong.brief.pss',
              patterns=inc('doc-decoration', 'doc-value-hints-own', 'doc-inline'))
    return brief, rules


repo['doc-decoration'] = r('punctuation.definition.comment.documentation.pss', match=rf'^{DOC_DECOR}')
_brief_b, _rules_b = doc_body('block')
_brief_l, _rules_l = doc_body('line')
repo['doc-body-block'] = {'patterns': _rules_b}
repo['doc-body-line'] = {'patterns': _rules_l}
repo['comments'] = {'patterns': [
    # /** and /*! (not /**/ or /*** text), plus banner blocks: a line of stars ending the line (/*****...)
    r('comment.block.documentation.pss', begin=r'(/\*(?:\*{2,}(?=\s*$)|[*!](?![*/])))(<)?', end=r'\**\*/',
      beginCaptures=caps('punctuation.definition.comment.begin.documentation.pss',
                         'punctuation.definition.comment.member.pss'),
      endCaptures=whole('punctuation.definition.comment.end.documentation.pss'),
      patterns=[_brief_b] + inc('doc-body-block')),
    r('comment.block.pss', begin=r'/\*', end=r'\*/', captures=whole('punctuation.definition.comment.pss')),
    r('comment.line.documentation.pss', begin=r'(//(?:/(?!/)|!))(<)?', end=r'^(?!\s*//[/!])',
      beginCaptures=caps('punctuation.definition.comment.documentation.pss',
                         'punctuation.definition.comment.member.pss'),
      patterns=[_brief_l] + inc('doc-body-line')),
    r('comment.line.double-slash.pss', begin='//', end='$',
      beginCaptures=whole('punctuation.definition.comment.pss')),
]}

# ---- Annotations (B.1 annotation_usage) ----------------------------------------------------------------
repo['annotation-usage'] = {'patterns': [
    r('meta.annotation.pss', match=rf'(@)\s*((?:::)?(?:{ID}\s*::\s*)*)({ID})',
      captures=caps('punctuation.definition.annotation.pss', 'entity.name.namespace.pss',
                    {'patterns': [r('support.type.annotation.pss', match=r'\b(?:code_doc|doc)\b'),
                                  r('entity.name.type.annotation.pss', match='.+')]})),
]}

# ---- Triple-quoted string special elements (4.7.1) ----------------------------------------------------
# Every special element also stops at """ : the literal ends there lexically, even if the element is unclosed.
repo['mustache'] = r('meta.embedded.expression.mustache.pss', begin=r'\{\{', end=r'\}\}|(?=""")',
                     beginCaptures=whole('punctuation.section.embedded.begin.pss'),
                     endCaptures=whole('punctuation.section.embedded.end.pss'),
                     patterns=inc('expression'))
repo['template-directive'] = {'patterns': [
    r('keyword.control.directive.end.pss', match=r'\{%%\}'),
    r('meta.embedded.directive.pss', begin=r'\{%', end=r'%\}|(?=""")',
      beginCaptures=whole('punctuation.section.embedded.begin.pss'),
      endCaptures=whole('punctuation.section.embedded.end.pss'),
      patterns=inc('declaration-statement', 'variable-declarations', 'expression')),
]}
repo['template-comment'] = {'patterns': [
    r('comment.line.template.pss', begin=r'\{#\}', end=r'$|(?=""")',
      beginCaptures=whole('punctuation.definition.comment.pss')),
    r('comment.block.template.pss', begin=r'\{#', end=r'#\}|(?=""")',
      captures=whole('punctuation.definition.comment.pss')),
]}
repo['template-elements'] = {'patterns': inc('template-comment', 'template-directive', 'mustache')}
repo['format-specifier'] = r('constant.other.placeholder.pss',
                             match=r'%(?:%|[-+ #0]*(?:\d+)?(?:\.\d*)?[duxXobBeEfgGsnp])')

# ---- Strings (4.7, B.21) -------------------------------------------------------------------------------
repo['string-double'] = r('string.quoted.double.pss', begin=r'"(?!"")', end=r'"|$',
                          beginCaptures=whole('punctuation.definition.string.begin.pss'),
                          endCaptures=whole('punctuation.definition.string.end.pss'),
                          patterns=[
                              r('constant.character.escape.pss', match=r'''\\(?:[0-7]{3}|['"?\\abfnrtv])'''),
                              r('invalid.illegal.unknown-escape.pss', match=r'\\.'),
                              {'include': '#format-specifier'},
                          ])
repo['string-triple'] = r('string.quoted.triple.pss', begin='"""', end='"""',
                          beginCaptures=whole('punctuation.definition.string.begin.pss'),
                          endCaptures=whole('punctuation.definition.string.end.pss'),
                          patterns=inc('template-elements', 'format-specifier'))
repo['strings'] = {'patterns': inc('string-triple', 'string-double')}

# ---- Target templates (B.4 target_code_exec_block / target_file_exec_block, B.6 target_template_function)
# Embedded body: a `while` region holds the foreign grammar on lines that do not contain the closing """,
# so unbalanced foreign constructs (e.g. a C '{' opened in one {% if %} branch) are discarded at the line
# with the closing delimiter instead of leaking past it. Content on the opening/closing line is tokenized
# directly by the outer rule.
LANGS = [  # (language_identifier regex, key, embedded grammar or None)
    ('DPI_C|C', 'c', 'source.c'),
    ('CPP', 'cpp', 'source.cpp'),
    ('SV', 'sv', 'source.systemverilog'),
]


def embedded_body(key, grammar):
    inner = inc('template-elements') + ([{'include': grammar}] if grammar else [])
    content = f'meta.embedded.block.{key}.pss' if grammar else 'string.unquoted.target-template.pss'
    return r(f'meta.target-template.{key}.pss', begin='"""', end='"""',
             beginCaptures=whole('string.quoted.triple.pss punctuation.definition.string.begin.pss'),
             endCaptures=whole('string.quoted.triple.pss punctuation.definition.string.end.pss'),
             contentName=content,
             patterns=[r(None, begin=r'\G(?!.*""")', **{'while': r'^(?!.*""")'}, patterns=inner)] + inner)


for _, key, grammar in LANGS:
    repo[f'template-body-{key}'] = embedded_body(key, grammar)
repo['template-body-generic'] = embedded_body('generic', None)

# exec_block_tag ::= type_identifier [struct_literal]   (precedes ':' before the template string)
repo['exec-block-tag'] = r(None, match=rf'({QID})\s*(?=\{{|:(?!:))', captures=caps('entity.name.type.tag.pss'))

target_rules = []
for lang, key, _ in LANGS + [(ID, 'generic', None)]:
    lang_scope = 'support.constant.language.pss' if key != 'generic' else 'constant.other.language.pss'
    lang_re = f'(?i:{lang})' if key != 'generic' else lang
    target_rules.append(r('meta.exec.target-template.pss',
                          begin=rf'\b(exec)\s+({EXEC_KINDS})\s+({lang_re})\s*(=)',
                          beginCaptures=caps('storage.type.exec.pss', 'entity.name.function.exec.pss', lang_scope,
                                             'keyword.operator.assignment.pss'),
                          end=r'(?<=""")|(?=;)',
                          patterns=inc('comments', f'template-body-{key}', 'string-double', 'exec-block-tag',
                                       'expression')))
    target_rules.append(r('meta.function.target-template.pss',
                          begin=rf'\b(target)\s+({lang_re})\s+(?:(static)\s+)?(function)\b',
                          beginCaptures=caps('storage.modifier.pss', lang_scope, 'storage.modifier.pss',
                                             'storage.type.function.pss'),
                          end=r'(?<=""")|(?=;)',
                          patterns=inc('comments', f'template-body-{key}', 'string-double', 'function-name',
                                       'variable-declarations', 'type-names', 'expression')))
repo['target-template'] = {'patterns': target_rules}

# exec file filename_string = [tag :] string_literal ;   -- embed by the file extension when it is literal
FILE_EXT = [(r'c|h', 'c'), (r'cpp|cc|cxx|hpp|hh|hxx|ipp', 'cpp'), (r'sv|svh|v|vh', 'sv')]
exec_file = []
for ext, key in FILE_EXT:
    exec_file.append(r('meta.exec.target-file.pss',
                       begin=rf'\b(exec)\s+(file)\s+("(?:"")?[^"]*\.(?:{ext})(?:"")?")\s*(=)',
                       beginCaptures=caps('storage.type.exec.pss', 'keyword.other.file.pss',
                                          {'patterns': inc('strings')}, 'keyword.operator.assignment.pss'),
                       end=r'(?<=""")|(?=;)',
                       patterns=inc('comments', f'template-body-{key}', 'string-double', 'exec-block-tag',
                                    'expression')))
exec_file.append(r(None, match=r'\b(exec)\s+(file)\b', captures=caps('storage.type.exec.pss', 'keyword.other.file.pss')))
repo['exec-file'] = {'patterns': exec_file}

# ---- Numbers (4.6, B.20) -------------------------------------------------------------------------------
repo['numbers'] = {'patterns': [
    r('constant.numeric.float.pss',
      match=r'\b[0-9][0-9_]*(?:\.[0-9][0-9_]*(?:[eE][+-]?[0-9][0-9_]*)?|[eE][+-]?[0-9][0-9_]*)\b'),
    r('constant.numeric.based.pss',
      match=r"(?:\b[1-9][0-9_]*\s*)?'[sS]?(?:[bB]\s*[01][01_]*|[oO]\s*[0-7][0-7_]*|[dD]\s*[0-9][0-9_]*|"
            r"[hH]\s*[0-9a-fA-F][0-9a-fA-F_]*)\b"),
    r('constant.numeric.hex.pss', match=r'\b0[xX][0-9a-fA-F][0-9a-fA-F_]*\b'),
    r('constant.numeric.binary.pss', match=r'\b0[bB][01][01_]*\b'),
    r('constant.numeric.octal.pss', match=r'\b0[0-7_]*\b'),
    r('constant.numeric.decimal.pss', match=r'\b[1-9][0-9_]*\b'),
    r('invalid.illegal.numeric.pss', match=r'\b0[0-9_]*[89][0-9_]*\b'),
]}

# ---- Conditional compilation (B.17) --------------------------------------------------------------------
repo['compile-directive'] = r(None, match=r'\b(compile)\s+(if|has|assert)\b',
                              captures=caps('keyword.control.directive.compile.pss',
                                            'keyword.control.directive.compile.pss'))

# ---- Type references ------------------------------------------------------------------------------------
repo['paren-group'] = r(None, begin=r'\(', end=r'\)', captures={'0': {'name': 'punctuation.section.parens.pss'}},
                         patterns=inc('paren-group', 'initializer-group', 'bracket-group', 'expression'))
repo['template-args'] = r('meta.template.arguments.pss', begin=rf'(?<=\b(?:{COLLECTIONS}))\s*(<)', end='>',
                          beginCaptures=caps('punctuation.definition.template.begin.pss'),
                          endCaptures={'0': {'name': 'punctuation.definition.template.end.pss'}},
                          patterns=inc('template-args', 'paren-group', 'type-keywords', 'expression'))
repo['template-args-capture'] = {'patterns': [r('punctuation.definition.template.pss', match='[<>]')]
                                 + inc('type-keywords', 'expression')}
repo['type-keywords'] = {'patterns': [
    r('storage.type.primitive.pss', match=rf'\b(?:{PRIMITIVES}|void)\b'),
    r('storage.type.collection.pss', match=rf'\b(?:{COLLECTIONS})\b'),
]}
repo['type-names'] = {'patterns': inc('template-args', 'type-keywords') + [
    r(None, match=rf'({QID})', captures=caps({'patterns': inc('builtins', 'scope-resolution') + [
        r('entity.name.type.pss', match=ID)]})),
]}

# ---- typedef (B.13) --------------------------------------------------------------------------------------
repo['typedef'] = r('meta.typedef.pss', begin=r'\b(typedef)\b', end=';',
                    beginCaptures=caps('storage.type.typedef.pss'),
                    endCaptures={'0': {'name': 'punctuation.terminator.statement.pss'}},
                    patterns=inc('comments') + [
                        r(None, match=rf'({WHOLE_NAME})\s*(?=;)', captures=caps('entity.name.type.typedef.pss')),
                    ] + inc('type-names', 'expression'))

# ---- enum (B.13 enum_declaration, B.1 extend enum) --------------------------------------------------------
repo['enum-body'] = r('meta.enum.body.pss', begin=r'\{', end=r'\}',
                      captures={'0': {'name': 'punctuation.section.braces.pss'}},
                      patterns=inc('comments', 'annotation-usage') + [
                          r(None, match=r'(=)([^,}]*)', captures=caps('keyword.operator.assignment.pss',
                                                                      {'patterns': inc('expression')})),
                      ] + inc('escaped-identifier', 'punctuation'))
repo['enum-declaration'] = {'patterns': [
    r('meta.enum.pss', begin=rf'\b(?:(extend)\s+)?(enum)\s+((?:::\s*)?{ID}(?:\s*::\s*{ID})*)',
      beginCaptures=caps('storage.modifier.extend.pss', 'storage.type.enum.pss', 'entity.name.type.enum.pss'),
      end=r'(?<=\})|(?=;)',
      patterns=inc('comments', 'enum-body') + [
          r(None, match=r'(:)(?!:)', captures=caps('punctuation.separator.inheritance.pss'))
      ] + inc('type-names', 'expression')),
]}

# ---- Type declaration headers (B.2, B.3, B.8, B.15, B.16, B.1 annotation, B.9 symbol, B.12 category params)
repo['template-params'] = r('meta.template.parameters.pss', begin='<', end='>',
                            captures={'0': {'name': 'punctuation.definition.template.pss'}},
                            patterns=inc('comments') + [
                                r(None, match=rf'\b({CATEGORY_KW})\s+({NAME})',
                                  captures=caps('storage.type.category.pss', 'entity.name.type.parameter.pss')),
                                r(None, match=r'(:)(?!:)', captures=caps('punctuation.separator.inheritance.pss')),
                            ] + inc('paren-group', 'variable-declarations', 'type-names', 'expression'))
repo['decl-ports'] = r('meta.parameters.pss', begin=r'\(', end=r'\)',
                       captures={'0': {'name': 'punctuation.section.parens.pss'}},
                       patterns=inc('comments', 'variable-declarations', 'statements'))
repo['super-spec'] = r(None, match=rf'(:)(?!:)\s*({QID})',
                       captures=caps('punctuation.separator.inheritance.pss',
                                     {'patterns': inc('builtins', 'scope-resolution') + [
                                         r('entity.other.inherited-class.pss', match=ID)]}))
repo['type-declaration'] = {'patterns': [
    # `ref action x`, `ref component c` (B.13 reference_type with category): not a declaration
    r(None, match=rf'\b(ref)\s+({TYPE_DECL_KW})\b(?:\s+({NAME})(?=\s*[;,=\[)]))?',
      captures=caps('storage.modifier.pss', 'storage.type.category.pss', NAME_CAP)),
    r(None, match=rf'\b(type)\s+{NOT_KW}({NAME})(?=\s*[,)>=])',
      captures=caps('storage.type.category.pss', 'entity.name.type.parameter.pss')),
    # activity_data_field ::= action data_declaration
    r(None, match=rf'\b(action)\s+(?=(?:{PRIMITIVES}|{COLLECTIONS})\b|{QID}(?:{TARGS})?\s+{ID}\s*[;,=\[])',
      captures=caps('storage.modifier.pss')),
    # symbol_declaration (B.9): a named, parameterized activity fragment, invoked like a function (`sym(3);`)
    r('meta.declaration.symbol.pss', begin=rf'\b(symbol)\s+{NOT_KW}({NAME})',
      beginCaptures=caps('storage.type.symbol.pss', 'entity.name.function.symbol.pss'),
      end=r'(?=[{;])',
      patterns=inc('comments', 'decl-ports')),
    r('meta.declaration.pss', begin=rf'\b({TYPE_DECL_KW})\s+{NOT_KW}({NAME})',
      beginCaptures=caps('storage.type.$1.pss', 'entity.name.type.$1.pss'),
      end=r'(?=[{;,)>=])',
      patterns=inc('comments', 'template-params', 'decl-ports', 'super-spec') + [
          r(None, match=rf'(,)\s*({QID})', captures=caps('punctuation.separator.comma.pss', 'entity.other.inherited-class.pss')),
      ]),
    # import class C [: A, B] { prototypes }
    r('meta.declaration.import-class.pss', begin=rf'\b(import)\s+(class)\s+({NAME})',
      beginCaptures=caps('keyword.other.import.pss', 'storage.type.class.pss', 'entity.name.type.class.pss'),
      end=r'(?=[{;])',
      patterns=inc('comments', 'super-spec') + [
          r(None, match=rf'(,)\s*({QID})', captures=caps('punctuation.separator.comma.pss', 'entity.other.inherited-class.pss')),
      ]),
]}

# ---- Other declaration-level statements ---------------------------------------------------------------
repo['declarations'] = {'patterns': [
    r(None, match=rf'\b(package)\s+({ID}(?:\s*::\s*{ID})*)',
      captures=caps('storage.type.package.pss', 'entity.name.namespace.pss')),
    r(None, match=rf'\b(import)\s+((?:::)?{ID}(?:\s*::\s*{ID})*)(?:\s*(::)\s*(\*))?(?:\s+(as)\s+({ID}))?\s*(?=;)',
      captures=caps('keyword.other.import.pss',
                    {'patterns': inc('builtins') + [r('entity.name.namespace.pss', match=ID),
                                                    r('punctuation.separator.scope-resolution.pss', match='::')]},
                    'punctuation.separator.scope-resolution.pss', 'keyword.operator.wildcard.pss',
                    'keyword.other.as.pss', 'entity.name.namespace.alias.pss')),
    r(None, match=rf'\b(extend)\s+(annotation|component|resource|monitor|action|buffer|stream|struct|state)\s+((?:::\s*)?{ID}(?:\s*::\s*{ID})*)',
      captures=caps('storage.modifier.extend.pss', 'storage.type.$2.pss', 'entity.name.type.pss')),
    r(None, match=rf'\b(override)\s+(action)\s+({NAME})',
      captures=caps('storage.modifier.override.pss', 'storage.type.action.pss', 'entity.name.type.action.pss')),
    # import [target|solve] [lang] [static] [pure] function ... (B.6) ; export target function T ;
    r(None, match=rf'\b(import|export)\s+(?:(target|solve)\s+)?(?:({ID})\s+)?(?=(?:static\s+)?(?:pure\s+)?function\b)',
      captures=caps('keyword.other.$1.pss', 'storage.modifier.platform.pss',
                    {'patterns': [r('storage.modifier.pss', match=r'\b(?:static|pure)\b'),
                                  r('support.constant.language.pss', match=r'.+')]})),
    # export [target|solve] action_type ( params ) ;
    r(None, match=rf'\b(export)\s+(?:(target|solve)\s+)?(?!function\b)({QID})\s*(?=\()',
      captures=caps('keyword.other.export.pss', 'storage.modifier.platform.pss', 'entity.name.type.action.pss')),
    r(None, match=r'\b(constraint)\s+(parallel|sequence)\b',
      captures=caps('storage.type.constraint.pss', 'keyword.control.pss')),
    r(None, match=rf'\b(constraint)\s+(?:(numeric|{PRIMITIVES})\s+)?({ID})(?=\s*[({{])',
      captures=caps('storage.type.constraint.pss', 'storage.type.category.pss', 'entity.name.function.constraint.pss')),
    r(None, match=rf'\b(constraint)\s+({QID})\s+({ID})(?=\s*\()',
      captures=caps('storage.type.constraint.pss', 'entity.name.type.pss', 'entity.name.function.constraint.pss')),
    r(None, match=rf'({ID})\s*(:)\s*(?=(?:coverpoint|cross)\b)',
      captures=caps('entity.name.label.coverage.pss', 'punctuation.separator.label.pss')),
    r(None, match=rf'\b(illegal_bins|ignore_bins|bins)\s+({ID})',
      captures=caps('keyword.other.bins.pss', NAME_CAP)),
    r(None, match=r'\b(public|protected|private)\s*(:)(?!:)',
      captures=caps('storage.modifier.access.pss', 'punctuation.separator.pss')),
    r(None, match=rf'\b(type)\s+({QID})\s+(with)\s+({QID})',
      captures=caps('keyword.other.override.pss', 'entity.name.type.pss', 'keyword.other.with.pss', 'entity.name.type.pss')),
    r(None, match=rf'\b(instance)\s+({ID}(?:\s*\[[^\]]*\])*(?:\s*\.\s*{ID}(?:\s*\[[^\]]*\])*)*)\s+(with)\s+({QID})',
      captures=caps('keyword.other.override.pss', {'patterns': inc('expression')}, 'keyword.other.with.pss',
                    'entity.name.type.pss')),
    r(None, match=rf'\b(do)\s+((?:::)?{ID}(?:\s*::\s*{ID})*)',
      captures=caps('keyword.control.do.pss', {'patterns': inc('builtins', 'scope-resolution') + [
          r('entity.name.type.action.pss', match=ID)]})),
    r(None, match=rf'\b(cover)\s+((?:::)?{ID}(?:\s*::\s*{ID})*)\s*(?=;)',
      captures=caps('keyword.other.cover.pss', 'entity.name.type.monitor.pss')),
    r(None, match=r'\b(exec)\s+(' + EXEC_KINDS + r')\b', captures=caps('storage.type.exec.pss', 'entity.name.function.exec.pss')),
]}

# ---- Functions (B.5) -------------------------------------------------------------------------------------
repo['function-name'] = r(None, match=rf'({WHOLE_NAME})\s*(?=\()', captures=caps('entity.name.function.pss'))
repo['function-declaration'] = r('meta.function.pss', begin=r'\b(function)\b', end=r'(?=[(;{=])',
                                 beginCaptures=caps('storage.type.function.pss'),
                                 patterns=inc('comments', 'function-name') + [
                                     r(None, match=rf'({QID})\s*(?=;)', captures=caps('entity.name.function.pss')),
                                 ] + inc('type-names', 'numbers', 'operators', 'punctuation'))

# ---- Data declarations (B.11, B.7 procedural_data_declaration, B.5 parameters, B.12 value params) ---------
DECL_END = r'\s*(?=[;,=\[)>])'
repo['variable-declarations'] = {'patterns': [
    r(None, match=rf'\b({PRIMITIVES})\b({DIMS})?(?:{DOMAIN})?\s+{NOT_KW}({NAME}){DECL_END}',
      captures=caps('storage.type.primitive.pss', {'patterns': inc('expression')}, 'keyword.operator.word.in.pss',
                    {'patterns': inc('expression')}, NAME_CAP)),
    r(None, match=rf'\b(numeric)\s+{NOT_KW}({NAME}){DECL_END}',
      captures=caps('storage.type.category.pss', NAME_CAP)),
    r(None, match=rf'(\.\.\.)\s*{NOT_KW}({NAME})(?=\s*\))',
      captures=caps('keyword.operator.varargs.pss', NAME_CAP)),
    r(None, match=rf'\b({COLLECTIONS})({TARGS})\s+{NOT_KW}({NAME}){DECL_END}',
      captures=caps('storage.type.collection.pss', {'patterns': inc('template-args-capture')},
                    NAME_CAP)),
    r(None, match=rf'(?<![\w.$\\])({QID})({TARGS})?(?:{DOMAIN})?\s+{NOT_KW}({NAME}){DECL_END}',
      captures=caps({'patterns': inc('builtins', 'scope-resolution') + [r('entity.name.type.pss', match=ID)]},
                    {'patterns': inc('template-args-capture')}, 'keyword.operator.word.in.pss',
                    {'patterns': inc('expression')}, NAME_CAP)),
    # covergroup_type_instantiation / import-class prototypes: `T name(` -- colour the type, the call colours the name
    r(None, match=rf'(?<![\w.$\\])({QID})({TARGS})?\s+(?={NOT_KW}{ID}\s*\()',
      captures=caps({'patterns': inc('builtins', 'scope-resolution') + [r('entity.name.type.pss', match=ID)]},
                    {'patterns': inc('template-args-capture')})),
]}

# Declaration *statements* (B.11 data_declaration, B.7 procedural_data_declaration, B.2 object refs):
#   [modifiers] data_type name [dims] [= init] { , name [dims] [= init] } ;
# Only a statement boundary (line start, or after ; { } or the {% of a directive) can start one, which is what
# separates `int a, b;` from value lists such as `{a, b}`. The region consumes {...} (...) [...] groups whole, so
# only its top-level commas separate declarators. It ends before ';', before any '{' that is not an initializer
# (a function body after a parameter list split over lines), and before an unmatched ')' or '}'.
STMT_START = r'(?:^|(?<=[;{}%]))\s*'
DECL_MODS = r'((?:\b(?:rand|static|const|public|private|protected|input|output|inout|lock|share|action|instance|mutable|ref)\s+)*)'
FIRST_END = r'(?=\s*[;,=\[])'
MODS_CAP = {'patterns': [r('storage.modifier.pss', match=r'\baction\b')] + inc('keywords')}
TYPE_CAP = {'patterns': inc('builtins', 'scope-resolution') + [r('entity.name.type.pss', match=ID)]}
repo['initializer-group'] = r(None, begin=r'\{', end=r'\}', captures={'0': {'name': 'punctuation.section.braces.pss'}},
                              patterns=inc('initializer-group', 'paren-group', 'bracket-group', 'expression'))
repo['bracket-group'] = r(None, begin=r'\[', end=r'\]', captures={'0': {'name': 'punctuation.section.brackets.pss'}},
                          patterns=inc('initializer-group', 'paren-group', 'bracket-group', 'expression'))
repo['declarator-list'] = {'patterns': inc('comments') + [
    # initializer aggregate: `= {...}` (a bare top-level '{' ends the statement instead)
    r(None, begin=r'(=)\s*(\{)', end=r'\}',
      beginCaptures=caps('keyword.operator.assignment.pss', 'punctuation.section.braces.pss'),
      endCaptures={'0': {'name': 'punctuation.section.braces.pss'}},
      patterns=inc('initializer-group', 'paren-group', 'bracket-group', 'expression')),
    # `, name` on the same line
    r(None, match=rf'(,)\s*{NOT_KW}({NAME})(?=\s*(?:[;,=\[]|$))',
      captures=caps('punctuation.separator.comma.pss', NAME_CAP)),
    # `,` at end of line: the next declarator name is the first token of a following line
    r(None, begin=r'(,)(?=\s*(?://.*)?$)', end=rf'{NOT_KW}({NAME})(?=\s*(?:[;,=\[]|$))|(?=[^\s/])',
      beginCaptures=caps('punctuation.separator.comma.pss'),
      endCaptures=caps(NAME_CAP),
      patterns=inc('comments')),
] + inc('paren-group', 'bracket-group', 'variable-declarations', 'expression')}
# ... and at the end of a line that does not continue the statement (so a missing ';' cannot swallow later lines)
DECL_REGION = dict(end=r'(?=[;{})]|%\})|(?<=[^\s,=(\[{+\-*/%&|^<>?:!~])\s*$', patterns=inc('declarator-list'))
repo['declaration-statement'] = {'patterns': [
    r('meta.declaration.variable.pss',
      begin=rf'{STMT_START}{DECL_MODS}\b({PRIMITIVES})\b({DIMS})?(?:{DOMAIN})?\s+{NOT_KW}({NAME}){FIRST_END}',
      beginCaptures=caps(MODS_CAP, 'storage.type.primitive.pss', {'patterns': inc('expression')},
                         'keyword.operator.word.in.pss', {'patterns': inc('expression')}, NAME_CAP),
      **DECL_REGION),
    r('meta.declaration.variable.pss',
      begin=rf'{STMT_START}{DECL_MODS}\b({COLLECTIONS})({TARGS})\s+{NOT_KW}({NAME}){FIRST_END}',
      beginCaptures=caps(MODS_CAP, 'storage.type.collection.pss', {'patterns': inc('template-args-capture')},
                         NAME_CAP),
      **DECL_REGION),
    r('meta.declaration.variable.pss',
      begin=rf'{STMT_START}{DECL_MODS}({QID})({TARGS})?(?:{DOMAIN})?\s+{NOT_KW}({NAME}){FIRST_END}',
      beginCaptures=caps(MODS_CAP, TYPE_CAP, {'patterns': inc('template-args-capture')},
                         'keyword.operator.word.in.pss', {'patterns': inc('expression')}, NAME_CAP),
      **DECL_REGION),
]}

# ---- Labels and loop iterators (B.9 label_identifier, B.7/B.9/B.14 iterator/index) -------------------------
repo['labels'] = r(None, match=rf'(?:^|(?<=[;{{]))\s*({ID})\s*(\[\s*\])?\s*(:)(?![:=/])(?!\s*(?:coverpoint|cross)\b)',
                   captures=caps({'patterns': [r('storage.modifier.access.pss', match=r'\b(?:protected|private|public)\b'),
                                               r('keyword.control.pss', match=r'\bdefault\b'),
                                               r('entity.name.label.pss', match='.+')]},
                                 'punctuation.definition.array.pss', 'punctuation.separator.label.pss'))
repo['iterator'] = r(None, match=rf'(\()\s*({ID})\s*(:)(?![:=/])',
                     captures=caps('punctuation.section.parens.pss', NAME_CAP,
                                   'punctuation.separator.colon.pss'))

# ---- Keywords (Table 3) ----------------------------------------------------------------------------------
repo['keywords'] = {'patterns': [
    r('constant.language.boolean.pss', match=r'\b(?:true|false)\b'),
    r('constant.language.null.pss', match=r'\bnull\b'),
    r('variable.language.this.pss', match=r'\bthis\b'),
    r('variable.language.super.pss', match=r'\bsuper\b'),
    r('keyword.control.join.pss', match=r'\b(?:join_branch|join_select|join_first|join_none)\b'),
    r('keyword.control.pss', match=rf'\b(?:{CONTROL})\b'),
    r('keyword.operator.word.in.pss', match=r'\bin\b'),
    r('storage.type.primitive.pss', match=rf'\b(?:{PRIMITIVES}|void)\b'),
    r('storage.type.collection.pss', match=rf'\b(?:{COLLECTIONS})\b'),
    r('storage.type.category.pss', match=r'\b(?:numeric|type)\b'),
    r('storage.type.$0.pss', match=rf'\b(?:{STORAGE_TYPES})\b'),
    r('storage.modifier.pss', match=rf'\b(?:{MODIFIERS})\b'),
    r('keyword.other.bins.pss', match=r'\b(?:illegal_bins|ignore_bins|bins)\b'),
    r('entity.name.function.exec.pss', match=rf'\b(?:{EXEC_KINDS})\b'),
    r('keyword.other.$0.pss', match=rf'\b(?:{OTHER_KW})\b'),
    r('keyword.control.directive.compile.pss', match=r'\bcompile\b'),
]}

# ---- Calls, library, paths ---------------------------------------------------------------------------------
repo['function-call'] = {'patterns': [
    r(None, match=rf'(\.)\s*({METHODS})\s*(?=\()', captures=caps('punctuation.accessor.pss', 'support.function.method.pss')),
    r(None, match=rf'(?<![\w.])({LIB_FUNCS})\s*(?=\()', captures=caps('support.function.pss')),
    r(None, match=rf'\b{NOT_KW}({ID})\s*(?=\()', captures=caps('entity.name.function.pss')),
]}
repo['builtins'] = {'patterns': [
    r('support.class.package.pss', match=rf'\b(?:{PACKAGES})\b'),
    r('support.type.pss', match=rf'\b(?:{LIB_TYPES})\b'),
    r('support.constant.pss', match=rf'(?<![.\w])(?:{LIB_CONSTS})\b'),
    r(None, match=rf'\b(option)\s*(\.)\s*({ID})',
      captures=caps('variable.language.option.pss', 'punctuation.accessor.pss',
                    {'patterns': [r('support.variable.option.pss', match=rf'\b(?:{OPTIONS})\b'),
                                  r('invalid.illegal.option.pss', match='.+')]})),
    r(None, match=r'(::)\s*(nbytes|nbits)\b', captures=caps('punctuation.separator.scope-resolution.pss', 'support.variable.pss')),
    r(None, match=r'\b(instance_id|initial|comp|prev|uid)\b(?!\s*\()', captures=caps('variable.language.builtin.pss')),
]}
repo['scope-resolution'] = {'patterns': [
    r(None, match=rf'{WORD_START}({ID})(?=\s*(?:<[^<>;{{}}]*>\s*)?::)',
      captures=caps({'patterns': inc('builtins') + [r('entity.name.namespace.pss', match='.+')]})),
    r(None, match=r'(::)\s*(\*)', captures=caps('punctuation.separator.scope-resolution.pss', 'keyword.operator.wildcard.pss')),
    r('punctuation.separator.scope-resolution.pss', match='::'),
]}
# struct_literal_item / annotation_param_item / action_initializer: .name = expr
repo['member-init'] = r(None, match=rf'(?<![\w)\]])\s*(\.)\s*({ID})\s*(?==(?!=))',
                        captures=caps('punctuation.accessor.pss', NAME_CAP))
repo['property-access'] = r(None, match=rf'(?<!\.)(\.)(?!\.)\s*({ID})\b(?!\s*\()',
                            captures=caps('punctuation.accessor.pss', {'patterns': [
                                r('variable.language.builtin.pss', match=r'\b(?:instance_id|initial|comp|prev|uid)\b')]}))
repo['escaped-identifier'] = r('variable.other.escaped.pss', match=r'(?<![\w"])\\[!-~]+')

# ---- Operators (B.18) and punctuation ---------------------------------------------------------------------
repo['operators'] = {'patterns': [
    r('keyword.operator.varargs.pss', match=r'\.\.\.'),
    r('keyword.operator.range.pss', match=r'\.\.'),
    r('keyword.operator.implication.pss', match='->'),
    r('keyword.operator.dist-weight.pss', match=':=|:/'),
    r('keyword.operator.assignment.compound.pss', match=r'<<=|>>=|\+=|-=|\|=|&='),
    r('keyword.operator.comparison.pss', match='==|!='),
    r('keyword.operator.bitwise.shift.pss', match='<<|>>'),
    r('keyword.operator.relational.pss', match='<=|>=|<|>'),
    r('keyword.operator.logical.pss', match=r'&&|\|\||!'),
    r('keyword.operator.arithmetic.pss', match=r'\*\*|[*/%+\-]'),
    r('keyword.operator.bitwise.pss', match=r'[&|^~]'),
    r('keyword.operator.ternary.pss', match=r'\?'),
    r('keyword.operator.assignment.pss', match='='),
]}
repo['punctuation'] = {'patterns': [
    r('punctuation.terminator.statement.pss', match=';'),
    r('punctuation.separator.comma.pss', match=','),
    r('punctuation.accessor.pss', match=r'\.'),
    r('punctuation.separator.colon.pss', match=':'),
    r('punctuation.section.braces.pss', match='[{}]'),
    r('punctuation.section.parens.pss', match='[()]'),
    r('punctuation.section.brackets.pss', match=r'[\[\]]'),
    r('punctuation.definition.annotation.pss', match='@'),
]}

# expression context (mustache, directives, initialisers, template arguments)
repo['expression'] = {'patterns': inc(
    'comments', 'strings', 'numbers', 'compile-directive', 'iterator', 'keywords', 'function-call', 'builtins',
    'scope-resolution', 'member-init', 'property-access', 'escaped-identifier',
    'operators', 'punctuation')}

# full statement context; order breaks ties between rules that match at the same column
repo['statements'] = {'patterns': inc(
    'comments', 'annotation-usage', 'target-template', 'exec-file', 'strings', 'numbers', 'compile-directive',
    'declaration-statement', 'typedef', 'enum-declaration', 'type-declaration', 'declarations', 'function-declaration',
    'variable-declarations', 'labels', 'iterator', 'keywords', 'function-call', 'builtins', 'scope-resolution',
    'member-init', 'property-access', 'escaped-identifier', 'operators', 'punctuation')}

EMBEDDED = ' | '.join(f'meta.embedded.block.{k}.pss' for _, k, _ in LANGS)
TEMPLATE_SPECIAL = 'comment.block.template.pss | comment.line.template.pss | meta.embedded.expression.mustache.pss | meta.embedded.directive.pss'

grammar = {
    '$schema': 'https://raw.githubusercontent.com/martinring/tmlanguage/master/tmlanguage.json',
    'name': 'PSS',
    'scopeName': 'source.pss',
    'fileTypes': ['pss'],
    'about': 'Portable Test and Stimulus Standard (PSS) 3.1 grammar — Accellera PSS 3.1 LRM (Clause 4, Annex B, C, D)',
    'tokenTypes': {'keywords': sorted(KEYWORDS)},
    'patterns': inc('statements'),
    # Keep template special elements live inside nested foreign-language scopes (C comments, strings, blocks).
    'injections': {
        f'L:({EMBEDDED}) - ({TEMPLATE_SPECIAL})': {'patterns': inc('template-elements')},
    },
    'repository': repo,
}

with open(OUT, 'w') as f:
    json.dump(grammar, f, indent=2, ensure_ascii=False)
    f.write('\n')
print('wrote', OUT, len(repo), 'repository rules')

# ---- Markdown injection: ```pss / ```c / ```sv fenced blocks in .md files ----------------------------------
# Same shape as VS Code's own Markdown fence rules; written next to the main grammar.
MD_FENCES = [('pss', 'source.pss', 'pss'), ('c|h', 'source.c', 'c'), ('sv|svh|systemverilog', 'source.systemverilog', 'sv')]
md = {
    'scopeName': 'markdown.pss.codeblock',
    'injectionSelector': 'L:text.html.markdown',
    'patterns': [r('markup.fenced_code.block.markdown',
                   begin=rf'(^|\G)(\s*)(`{{3,}}|~{{3,}})\s*(?i:({lang})((\s+|[,:?{{])[^`]*)?$)',
                   end=r'(^|\G)(\2|\s{0,3})(\3)\s*$',
                   beginCaptures={'3': {'name': 'punctuation.definition.markdown'},
                                  '4': {'name': 'fenced_code.block.language.markdown'},
                                  '5': {'name': 'fenced_code.block.language.attributes.markdown'}},
                   endCaptures={'3': {'name': 'punctuation.definition.markdown'}},
                   patterns=[r(None, begin=r'(^|\G)(\s*)(.*)', **{'while': r'(^|\G)(?!\s*([`~]{3,})\s*$)'},
                               contentName=f'meta.embedded.block.{key}', patterns=[{'include': scope}])])
                 for lang, scope, key in MD_FENCES],
}
MD_OUT = os.path.join(os.path.dirname(OUT), 'pss.markdownHighlighting.json')
with open(MD_OUT, 'w') as f:
    json.dump(md, f, indent=2, ensure_ascii=False)
    f.write('\n')
print('wrote', MD_OUT)
